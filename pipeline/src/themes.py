from __future__ import annotations

import re
from collections import Counter

THEME_KEYWORDS = {
    "saude": ["saúde", "saude", "hospital", "ubs", "sus", "médico", "medico"],
    "educacao": ["educação", "educacao", "escola", "universidade", "creche", "professor"],
    "seguranca": ["segurança", "seguranca", "polícia", "policia", "crime", "violência", "violencia"],
    "emprego": ["emprego", "trabalho", "renda", "economia", "indústria", "industria"],
    "infraestrutura": ["infraestrutura", "estrada", "transporte", "saneamento", "mobilidade"],
    "meio_ambiente": ["meio ambiente", "clima", "sustentável", "sustentavel", "água", "agua"],
}


def extract_themes(text: str) -> dict[str, float]:
    if not text:
        return {}
    lower = text.lower()
    counts: Counter[str] = Counter()
    for tema, kws in THEME_KEYWORDS.items():
        for kw in kws:
            counts[tema] += len(re.findall(re.escape(kw), lower))
    total = sum(counts.values()) or 1
    return {t: round(c / total, 4) for t, c in counts.items() if c > 0}
