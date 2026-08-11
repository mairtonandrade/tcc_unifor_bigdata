"""Scraper de propostas — stub ético.

Em produção, priorizar:
1) PDFs oficiais de plano de governo (quando publicados)
2) Páginas oficiais de candidatura / Divulgacand
Respeitar robots.txt, rate limit e ToS. Sem API key / login.
"""

from __future__ import annotations

from typing import Any


def scrape_propostas_stub(candidatos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Retorna lista vazia de propostas e marca enrichment pendente.

    Substituir por coleta real quando URLs oficiais estiverem disponíveis no ciclo 2026.
    """
    results = []
    for c in candidatos:
        results.append(
            {
                "sq_candidato": c.get("sq_candidato"),
                "propostas": [],
                "enrichment_status": "pending_no_source",
            }
        )
    return results
