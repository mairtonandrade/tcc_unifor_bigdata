"""Recalcula temas a partir dos textos já em fato_proposta."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client

from .config import ROOT
from .themes import extract_themes

load_dotenv(ROOT / ".env")


def main() -> None:
    client = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"])
    start = 0
    updated = 0
    while True:
        batch = (
            client.table("fato_proposta")
            .select("sq_candidato,texto")
            .range(start, start + 199)
            .execute()
            .data
            or []
        )
        if not batch:
            break
        by_sq: dict[str, dict[str, float]] = {}
        for row in batch:
            sq = str(row["sq_candidato"])
            themes = extract_themes(row.get("texto") or "")
            if not themes:
                continue
            # merge weights if multiple propostas
            acc = by_sq.setdefault(sq, {})
            for t, w in themes.items():
                acc[t] = max(acc.get(t, 0), float(w))
        for sq, themes in by_sq.items():
            for tema, peso in themes.items():
                client.table("gold_tema_candidato").upsert(
                    {"sq_candidato": sq, "tema": tema, "peso": float(peso)},
                    on_conflict="sq_candidato,tema",
                ).execute()
            client.table("gold_candidato_resumo").update({"temas": list(themes.keys())}).eq(
                "sq_candidato", sq
            ).execute()
            updated += 1
            print(f"temas {sq}: {list(themes.keys())}")
        if len(batch) < 200:
            break
        start += 200
    print(f"Candidatos com temas atualizados: {updated}")


if __name__ == "__main__":
    main()
