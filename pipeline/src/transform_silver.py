from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import BRONZE_TSE, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_URL
from .themes import extract_themes


SAMPLE_BENS = {
    "CE-GOV-001": [("Imóvel", "Apartamento Fortaleza", 450000), ("Veículo", "Carro", 80000)],
    "CE-SEN-001": [("Imóvel", "Casa", 320000)],
    "CE-DF-001": [("Aplicação", "Poupança", 50000)],
    "CE-DE-001": [("Veículo", "Moto", 15000)],
    "BR-PRES-001": [("Imóvel", "Apartamento", 900000), ("Outros", "Participações", 200000)],
}

SAMPLE_PROPOSTAS = {
    "CE-GOV-001": "Ampliar UBS e hospitais regionais; valorizar professores e creches em tempo integral.",
    "CE-SEN-001": "Fortalecer segurança pública integrada e investimentos em infraestrutura rodoviária.",
    "CE-DF-001": "Emprego jovem, indústria local e educação técnica profissionalizante.",
    "CE-DE-001": "Saneamento, mobilidade urbana e meio ambiente sustentável no Ceará.",
    "BR-PRES-001": "Saúde no SUS, educação básica e transição climática com emprego verde.",
}


def latest_bronze() -> Path:
    files = sorted(BRONZE_TSE.glob("candidatos_mvp_*.json"))
    if not files:
        raise FileNotFoundError("Nenhum bronze de candidatos. Rode run_ingest primeiro.")
    return files[-1]


def rows_from_bronze(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["rows"]


def build_silver_payload(rows: list[dict[str, Any]]) -> dict[str, list]:
    partidos = {}
    candidatos = []
    bens = []
    propostas = []
    temas = []

    for r in rows:
        sigla = (r.get("SG_PARTIDO") or "SEM").strip()
        partidos[sigla] = {
            "sigla": sigla,
            "nome": r.get("NM_PARTIDO") or sigla,
            "federacao": r.get("NM_FEDERACAO") or None,
        }
        sq = str(r.get("SQ_CANDIDATO"))
        candidatos.append(
            {
                "sq_candidato": sq,
                "nome_urna": r.get("NM_URNA_CANDIDATO") or r.get("NM_CANDIDATO"),
                "nome_completo": r.get("NM_CANDIDATO"),
                "numero": int(str(r.get("NR_CANDIDATO") or "0").strip() or 0),
                "cargo": r.get("DS_CARGO") or r.get("_cargo_norm"),
                "uf": r.get("SG_UF") or r.get("_uf_norm"),
                "partido_sigla": sigla,
                "situacao": r.get("DS_SITUACAO_CANDIDATURA"),
                "enrichment_status": "seed" if sq in SAMPLE_PROPOSTAS else "pending",
            }
        )
        for tipo, desc, valor in SAMPLE_BENS.get(sq, []):
            bens.append(
                {
                    "sq_candidato": sq,
                    "tipo": tipo,
                    "descricao": desc,
                    "valor": valor,
                }
            )
        texto = SAMPLE_PROPOSTAS.get(sq)
        if texto:
            propostas.append(
                {
                    "sq_candidato": sq,
                    "tema": None,
                    "titulo": "Plano (seed MVP)",
                    "texto": texto,
                    "fonte_url": "seed://mvp",
                }
            )
            for tema, peso in extract_themes(texto).items():
                temas.append({"sq_candidato": sq, "tema": tema, "peso": peso})

    return {
        "dim_partido": list(partidos.values()),
        "fato_candidato": candidatos,
        "fato_bem": bens,
        "fato_proposta": propostas,
        "gold_tema_candidato": temas,
    }


def build_gold(candidatos: list[dict], bens: list[dict], temas: list[dict]) -> dict[str, list]:
    patrimonio: dict[str, float] = {}
    qtd: dict[str, int] = {}
    for b in bens:
        sq = b["sq_candidato"]
        patrimonio[sq] = patrimonio.get(sq, 0) + float(b.get("valor") or 0)
        qtd[sq] = qtd.get(sq, 0) + 1

    temas_map: dict[str, list[str]] = {}
    for t in temas:
        temas_map.setdefault(t["sq_candidato"], []).append(t["tema"])

    resumo = []
    ranking: dict[tuple, dict] = {}
    for c in candidatos:
        sq = c["sq_candidato"]
        resumo.append(
            {
                "sq_candidato": sq,
                "nome_urna": c["nome_urna"],
                "numero": c["numero"],
                "cargo": c["cargo"],
                "uf": c["uf"],
                "partido_sigla": c["partido_sigla"],
                "situacao": c.get("situacao"),
                "patrimonio_total": patrimonio.get(sq, 0),
                "qtd_bens": qtd.get(sq, 0),
                "temas": temas_map.get(sq, []),
                "enrichment_status": c.get("enrichment_status"),
            }
        )
        key = (c["uf"], c["cargo"], c["partido_sigla"])
        slot = ranking.setdefault(
            key,
            {
                "uf": c["uf"],
                "cargo": c["cargo"],
                "partido_sigla": c["partido_sigla"],
                "qtd_candidatos": 0,
                "patrimonio_sum": 0.0,
            },
        )
        slot["qtd_candidatos"] += 1
        slot["patrimonio_sum"] += patrimonio.get(sq, 0)

    ranking_rows = []
    for slot in ranking.values():
        n = slot["qtd_candidatos"] or 1
        ranking_rows.append(
            {
                "uf": slot["uf"],
                "cargo": slot["cargo"],
                "partido_sigla": slot["partido_sigla"],
                "qtd_candidatos": slot["qtd_candidatos"],
                "patrimonio_medio": round(slot["patrimonio_sum"] / n, 2),
            }
        )

    return {"gold_candidato_resumo": resumo, "gold_ranking_partido": ranking_rows}


def push_to_supabase(payload: dict[str, list]) -> None:
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        print("Supabase não configurado — payload gerado apenas localmente.")
        return
    from supabase import create_client

    client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
    for table, rows in payload.items():
        if not rows:
            continue
        client.table(table).upsert(rows).execute()
        print(f"Upsert {table}: {len(rows)} rows")


def run_transform(push: bool = True) -> dict:
    rows = rows_from_bronze(latest_bronze())
    silver = build_silver_payload(rows)
    gold = build_gold(silver["fato_candidato"], silver["fato_bem"], silver["gold_tema_candidato"])
    full = {**silver, **gold}
    out = BRONZE_TSE.parent / "silver_gold_preview.json"
    out.write_text(json.dumps(full, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Preview: {out}")
    if push:
        # ordem FK
        ordered = {
            "dim_partido": full["dim_partido"],
            "fato_candidato": full["fato_candidato"],
            "fato_bem": full["fato_bem"],
            "fato_proposta": full["fato_proposta"],
            "gold_candidato_resumo": full["gold_candidato_resumo"],
            "gold_ranking_partido": full["gold_ranking_partido"],
            "gold_tema_candidato": full["gold_tema_candidato"],
        }
        push_to_supabase(ordered)
    return full


if __name__ == "__main__":
    run_transform(push=True)
