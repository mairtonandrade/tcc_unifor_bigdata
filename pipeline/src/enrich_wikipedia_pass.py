"""Passo 2: tenta Wikipedia para quem ainda está urls_only/not_found/pending."""

from __future__ import annotations

import os
import sys
import time
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client

from .enrich_external import extract_themes, load_rede_urls, save_bronze, wikipedia_summary
from .merge_external import merge_external

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


def _all_gold(client):
    rows = []
    start = 0
    while True:
        batch = (
            client.table("gold_candidato_resumo")
            .select("sq_candidato,nome_urna,cargo,partido_sigla,enrichment_status")
            .range(start, start + 999)
            .execute()
            .data
            or []
        )
        rows.extend(batch)
        if len(batch) < 1000:
            break
        start += 1000
    return rows


def main() -> None:
    # stdout sem buffer — facilita acompanhar progresso longo
    try:
        sys.stdout.reconfigure(line_buffering=True)  # type: ignore[attr-defined]
    except Exception:
        pass

    client = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"])
    allc = _all_gold(client)
    targets = [
        c
        for c in allc
        if c.get("enrichment_status") in {None, "pending", "not_found", "urls_only"}
    ]
    order = {
        "PRESIDENTE": 0,
        "GOVERNADOR": 1,
        "SENADOR": 2,
        "DEPUTADO_FEDERAL": 3,
        "DEPUTADO_ESTADUAL": 4,
    }
    targets.sort(key=lambda c: (order.get(c.get("cargo") or "", 9), c.get("nome_urna") or ""))
    print("targets", len(targets), Counter(c.get("enrichment_status") for c in targets), flush=True)
    rede = load_rede_urls()
    rows = []
    for i, c in enumerate(targets, 1):
        nome = c.get("nome_urna") or ""
        wiki = wikipedia_summary(nome, c.get("partido_sigla"))
        time.sleep(0.12)
        if wiki and wiki.get("ok"):
            print(f"[{i}/{len(targets)}] WIKI {c.get('cargo')} {nome}", flush=True)
            texto = (
                wiki["texto"]
                + "\n\n[Nota: trecho encyclopédico da Wikipedia; "
                "não substitui plano de governo oficial do TSE.]"
            )
            rows.append(
                {
                    "sq_candidato": str(c["sq_candidato"]),
                    "titulo": wiki["titulo"],
                    "texto": texto,
                    "tema": None,
                    "fonte_url": wiki["fonte_url"],
                    "temas": extract_themes(texto),
                    "enrichment_status": "wikipedia_context",
                    "origem": "wikipedia_pass2",
                    "redes_declaradas": rede.get(str(c["sq_candidato"]), [])[:15],
                }
            )
        elif i % 40 == 0:
            print(f"[{i}/{len(targets)}] progress hits={len(rows)}", flush=True)
    print("wiki hits", len(rows), flush=True)
    if not rows:
        return
    path = save_bronze(rows, prefix="propostas_wiki")
    print("saved", path, flush=True)
    path2 = save_bronze(rows, prefix="propostas_external")
    merge_external(push=True)
    print("merged", path2, flush=True)


if __name__ == "__main__":
    main()
