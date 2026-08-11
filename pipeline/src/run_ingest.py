from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import BRONZE_TSE
from .ingest_tse import filter_mvp_scope, normalize_cargo


def save_bronze_rows(name: str, rows: list[dict[str, Any]], source: str, url: str = "") -> Path:
    BRONZE_TSE.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = BRONZE_TSE / f"{name}_{ts}.json"
    payload = {
        "source": source,
        "url": url,
        "collected_at": ts,
        "row_count": len(rows),
        "rows": rows,
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def load_sample_or_csv(csv_path: Path | None = None) -> list[dict[str, Any]]:
    """Carrega CSV TSE (sep=;) ou dataset sintético para desenvolvimento."""
    if csv_path and csv_path.exists():
        with csv_path.open(encoding="latin-1", newline="") as f:
            reader = csv.DictReader(f, delimiter=";")
            return list(reader)
    # Seed didático (substituído quando houver CSV 2026)
    return [
        {
            "SQ_CANDIDATO": "CE-GOV-001",
            "NM_URNA_CANDIDATO": "Maria Silva",
            "NM_CANDIDATO": "Maria Silva Costa",
            "NR_CANDIDATO": "40",
            "SG_UF": "CE",
            "DS_CARGO": "Governador",
            "SG_PARTIDO": "EXA",
            "NM_PARTIDO": "Partido Exemplo A",
            "DS_SITUACAO_CANDIDATURA": "APTO",
        },
        {
            "SQ_CANDIDATO": "CE-SEN-001",
            "NM_URNA_CANDIDATO": "João Souza",
            "NM_CANDIDATO": "João Souza Lima",
            "NR_CANDIDATO": "123",
            "SG_UF": "CE",
            "DS_CARGO": "Senador",
            "SG_PARTIDO": "EXB",
            "NM_PARTIDO": "Partido Exemplo B",
            "DS_SITUACAO_CANDIDATURA": "APTO",
        },
        {
            "SQ_CANDIDATO": "CE-DF-001",
            "NM_URNA_CANDIDATO": "Ana Pereira",
            "NM_CANDIDATO": "Ana Pereira Dias",
            "NR_CANDIDATO": "4040",
            "SG_UF": "CE",
            "DS_CARGO": "Deputado Federal",
            "SG_PARTIDO": "EXA",
            "NM_PARTIDO": "Partido Exemplo A",
            "DS_SITUACAO_CANDIDATURA": "APTO",
        },
        {
            "SQ_CANDIDATO": "CE-DE-001",
            "NM_URNA_CANDIDATO": "Carlos Mendes",
            "NM_CANDIDATO": "Carlos Mendes Rocha",
            "NR_CANDIDATO": "40111",
            "SG_UF": "CE",
            "DS_CARGO": "Deputado Estadual",
            "SG_PARTIDO": "EXB",
            "NM_PARTIDO": "Partido Exemplo B",
            "DS_SITUACAO_CANDIDATURA": "APTO",
        },
        {
            "SQ_CANDIDATO": "BR-PRES-001",
            "NM_URNA_CANDIDATO": "Pedro Nacional",
            "NM_CANDIDATO": "Pedro Nacional Santos",
            "NR_CANDIDATO": "13",
            "SG_UF": "BR",
            "DS_CARGO": "Presidente",
            "SG_PARTIDO": "EXA",
            "NM_PARTIDO": "Partido Exemplo A",
            "DS_SITUACAO_CANDIDATURA": "APTO",
        },
        {
            "SQ_CANDIDATO": "SP-DF-999",
            "NM_URNA_CANDIDATO": "Fora do Escopo",
            "NM_CANDIDATO": "Fora",
            "NR_CANDIDATO": "1000",
            "SG_UF": "SP",
            "DS_CARGO": "Deputado Federal",
            "SG_PARTIDO": "EXA",
            "NM_PARTIDO": "Partido Exemplo A",
            "DS_SITUACAO_CANDIDATURA": "APTO",
        },
    ]


def run_ingest(csv_path: Path | None = None) -> Path:
    raw = load_sample_or_csv(csv_path)
    filtered = filter_mvp_scope(raw)
    for row in filtered:
        row["DS_CARGO"] = row.get("_cargo_norm") or normalize_cargo(row.get("DS_CARGO", ""))
        row["SG_UF"] = row.get("_uf_norm") or row.get("SG_UF")
    return save_bronze_rows("candidatos_mvp", filtered, source="tse_or_seed", url="")


if __name__ == "__main__":
    path = run_ingest()
    print(f"Bronze salvo em {path}")
