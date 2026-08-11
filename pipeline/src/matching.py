from __future__ import annotations


def score_candidato(perfil: dict[str, float], temas: dict[str, float]) -> float:
    """Score ponderado: soma(perfil[t] * temas[t]) / soma(perfil)."""
    if not perfil:
        return 0.0
    denom = sum(max(0.0, float(v)) for v in perfil.values())
    if denom <= 0:
        return 0.0
    numer = 0.0
    for tema, peso in perfil.items():
        numer += max(0.0, float(peso)) * float(temas.get(tema, 0.0))
    return numer / denom


def rank_candidatos(
    perfil: dict[str, float],
    candidatos: list[dict],
) -> list[dict]:
    ranked = []
    for c in candidatos:
        temas = c.get("temas") or {}
        if isinstance(temas, list):
            temas = {t: 1.0 for t in temas}
        s = score_candidato(perfil, temas)
        ranked.append({**c, "score": round(s, 4)})
    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked
