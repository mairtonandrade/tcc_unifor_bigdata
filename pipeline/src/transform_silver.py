from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import BRONZE_SCRAPE, BRONZE_TSE, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_URL
from .download_tse import parse_valor_bem
from .themes import extract_themes


def latest_bronze(prefix: str = "candidatos_mvp", directory: Path | None = None) -> Path:
    base = directory or BRONZE_TSE
    files = sorted(base.glob(f"{prefix}_*.json"))
    if not files:
        raise FileNotFoundError(f"Nenhum bronze {prefix} em {base}.")
    return files[-1]


def rows_from_bronze(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["rows"]


def situacao_candidato(row: dict[str, Any]) -> str | None:
    for key in (
        "DS_SITUACAO_CANDIDATURA",
        "DS_SITUACAO_CANDIDATO",
        "DS_DETALHE_SITUACAO_CAND",
        "DS_CANDIDATURA",
    ):
        val = (row.get(key) or "").strip()
        if val and val not in {"#NE", "#NULO", "-1"}:
            return val
    return row.get("DS_SITUACAO_CANDIDATURA")


def build_silver_payload(
    rows: list[dict[str, Any]],
    bens_rows: list[dict[str, Any]] | None = None,
    proposta_rows: list[dict[str, Any]] | None = None,
) -> dict[str, list]:
    partidos: dict[str, dict] = {}
    candidatos = []
    propostas_by_sq = {
        str(p.get("sq_candidato")): p
        for p in (proposta_rows or [])
        if p.get("sq_candidato")
    }

    for r in rows:
        sigla = (r.get("SG_PARTIDO") or "SEM").strip() or "SEM"
        partidos[sigla] = {
            "sigla": sigla,
            "nome": r.get("NM_PARTIDO") or sigla,
            "federacao": r.get("NM_FEDERACAO")
            if r.get("NM_FEDERACAO") not in {None, "#NULO", "#NE"}
            else None,
        }
        sq = str(r.get("SQ_CANDIDATO"))
        try:
            numero = int(str(r.get("NR_CANDIDATO") or "0").strip() or 0)
        except ValueError:
            numero = 0
        prop = propostas_by_sq.get(sq)
        enrichment = "pending"
        if prop:
            enrichment = prop.get("enrichment_status") or "ok"
        candidatos.append(
            {
                "sq_candidato": sq,
                "nome_urna": r.get("NM_URNA_CANDIDATO") or r.get("NM_CANDIDATO"),
                "nome_completo": r.get("NM_CANDIDATO"),
                "numero": numero,
                "cargo": r.get("DS_CARGO") or r.get("_cargo_norm"),
                "uf": r.get("SG_UF") or r.get("_uf_norm"),
                "partido_sigla": sigla,
                "situacao": situacao_candidato(r),
                "genero": r.get("DS_GENERO"),
                "grau_instrucao": r.get("DS_GRAU_INSTRUCAO"),
                "ocupacao": r.get("DS_OCUPACAO"),
                "enrichment_status": enrichment,
                "fonte": "tse",
            }
        )

    bens = []
    seen_bem: set[tuple] = set()
    for b in bens_rows or []:
        sq = str(b.get("SQ_CANDIDATO") or "")
        if not sq:
            continue
        tipo = b.get("DS_TIPO_BEM_CANDIDATO") or b.get("DS_TIPO_BEM")
        descricao = b.get("DS_BEM_CANDIDATO") or b.get("DS_BEM")
        valor = parse_valor_bem(b.get("VR_BEM_CANDIDATO") or b.get("VR_BEM"))
        key = (sq, tipo, descricao, valor)
        if key in seen_bem:
            continue
        seen_bem.add(key)
        bens.append(
            {
                "sq_candidato": sq,
                "tipo": tipo,
                "descricao": descricao,
                "valor": valor,
            }
        )

    propostas = []
    temas: list[dict] = []
    for p in proposta_rows or []:
        sq = str(p.get("sq_candidato") or "")
        texto = (p.get("texto") or "").strip()
        if not sq or not texto:
            continue
        # só candidatos do MVP (FK)
        if sq not in {c["sq_candidato"] for c in candidatos}:
            continue
        propostas.append(
            {
                "sq_candidato": sq,
                "tema": p.get("tema"),
                "titulo": p.get("titulo") or "Plano de governo (TSE)",
                "texto": texto,
                "fonte_url": p.get("fonte_url"),
            }
        )
        theme_weights = p.get("temas") or extract_themes(texto)
        for tema, peso in theme_weights.items():
            temas.append({"sq_candidato": sq, "tema": tema, "peso": float(peso)})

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
                "patrimonio_total": round(patrimonio.get(sq, 0), 2),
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


def _chunk(rows: list, size: int = 500):
    for i in range(0, len(rows), size):
        yield rows[i : i + size]


def clear_mvp_tables(client) -> None:
    """Remove lote anterior (seed + reloads) respeitando FKs."""
    order = [
        "gold_candidato_embedding",
        "gold_tema_candidato",
        "gold_candidato_resumo",
        "gold_ranking_partido",
        "fato_proposta",
        "fato_bem",
        "fato_coligacao",
        "fato_candidato",
    ]
    for table in order:
        try:
            # filtro amplo em texto/numérico para limpar tudo
            client.table(table).delete().neq("sq_candidato", "__never__").execute()
        except Exception:
            try:
                client.table(table).delete().gte("qtd_candidatos", 0).execute()
            except Exception as exc:
                print(f"aviso clear {table}: {exc}")


def push_to_supabase(payload: dict[str, list], replace: bool = True) -> None:
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        print("Supabase não configurado — payload gerado apenas localmente.")
        return
    from supabase import create_client

    client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
    if replace:
        clear_mvp_tables(client)

    conflict_map = {
        "dim_partido": "sigla",
        "fato_candidato": "sq_candidato",
        "gold_candidato_resumo": "sq_candidato",
        "gold_ranking_partido": "uf,cargo,partido_sigla",
        "gold_tema_candidato": "sq_candidato,tema",
    }

    for table, rows in payload.items():
        if not rows:
            print(f"Skip vazio {table}")
            continue
        total = 0
        on_conflict = conflict_map.get(table)
        for batch in _chunk(rows, 200 if table == "fato_proposta" else 400):
            q = client.table(table)
            if on_conflict:
                q.upsert(batch, on_conflict=on_conflict).execute()
            else:
                # fato_bem / fato_proposta: insert após clear
                q.insert(batch).execute()
            total += len(batch)
        print(f"Upsert {table}: {total} rows")


def run_transform(push: bool = True, replace: bool = True) -> dict:
    cand_rows = rows_from_bronze(latest_bronze("candidatos_mvp"))
    try:
        bens_rows = rows_from_bronze(latest_bronze("bens_mvp"))
    except FileNotFoundError:
        bens_rows = []
    try:
        proposta_rows = rows_from_bronze(
            latest_bronze("propostas_mvp", directory=BRONZE_SCRAPE)
        )
    except FileNotFoundError:
        proposta_rows = []

    silver = build_silver_payload(cand_rows, bens_rows, proposta_rows)
    gold = build_gold(
        silver["fato_candidato"],
        silver["fato_bem"],
        silver["gold_tema_candidato"],
    )
    full = {**silver, **gold}
    out = BRONZE_TSE.parent / "silver_gold_preview.json"
    # preview sem textos enormes
    preview = {
        **full,
        "fato_proposta": [
            {**p, "texto": (p.get("texto") or "")[:500] + "…"}
            for p in full["fato_proposta"]
        ],
    }
    out.write_text(json.dumps(preview, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Preview: {out} | candidatos={len(full['fato_candidato'])} "
        f"bens={len(full['fato_bem'])} propostas={len(full['fato_proposta'])} "
        f"temas={len(full['gold_tema_candidato'])}"
    )
    if push:
        ordered = {
            "dim_partido": full["dim_partido"],
            "fato_candidato": full["fato_candidato"],
            "fato_bem": full["fato_bem"],
            "fato_proposta": full["fato_proposta"],
            "gold_candidato_resumo": full["gold_candidato_resumo"],
            "gold_ranking_partido": full["gold_ranking_partido"],
            "gold_tema_candidato": full["gold_tema_candidato"],
        }
        push_to_supabase(ordered, replace=replace)
    return full


if __name__ == "__main__":
    run_transform(push=True, replace=True)
