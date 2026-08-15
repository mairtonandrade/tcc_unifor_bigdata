from __future__ import annotations

import re
from collections import Counter

THEME_KEYWORDS = {
    "saude": [
        "saúde",
        "saude",
        "hospital",
        "ubs",
        "sus",
        "médico",
        "medico",
        "vacina",
        "farmácia",
        "farmacia",
    ],
    "educacao": [
        "educação",
        "educacao",
        "escola",
        "universidade",
        "creche",
        "professor",
        "alfabetiza",
        "ensino",
    ],
    "seguranca": [
        "segurança",
        "seguranca",
        "polícia",
        "policia",
        "crime",
        "violência",
        "violencia",
        "milícia",
        "milicia",
        "tráfico",
        "trafico",
    ],
    "emprego": [
        "emprego",
        "trabalho",
        "renda",
        "economia",
        "econômico",
        "economico",
        "indústria",
        "industria",
        "inflação",
        "inflacao",
        "juros",
        "imposto",
        "tribut",
        "fiscal",
        "orçamento",
        "orcamento",
        "salário",
        "salario",
        "crédito",
        "credito",
        "pib",
        "investimento",
    ],
    "infraestrutura": [
        "infraestrutura",
        "estrada",
        "transporte",
        "saneamento",
        "mobilidade",
        "energia",
        "portos",
        "aeroporto",
        "ferrovi",
    ],
    "meio_ambiente": [
        "meio ambiente",
        "clima",
        "sustentável",
        "sustentavel",
        "água",
        "agua",
        "amazônia",
        "amazonia",
        "desmatamento",
        "energia limpa",
        "renováv",
        "renovav",
    ],
}


def extract_themes(text: str) -> dict[str, float]:
    if not text:
        return {}
    # PDFs com letras espaçadas ("A V A N Ç A R") → colapsa runs de letras isoladas
    collapsed = re.sub(r"(?<=\b\w) (?=\w\b)", "", text)
    lower = collapsed.lower()
    counts: Counter[str] = Counter()
    for tema, kws in THEME_KEYWORDS.items():
        for kw in kws:
            counts[tema] += len(re.findall(re.escape(kw), lower))
    total = sum(counts.values()) or 1
    return {t: round(c / total, 4) for t, c in counts.items() if c > 0}
