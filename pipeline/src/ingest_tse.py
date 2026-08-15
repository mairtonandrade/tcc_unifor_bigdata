from __future__ import annotations

from typing import Any, Iterable


def normalize_cargo(ds_cargo: str) -> str:
    c = (ds_cargo or "").strip().upper()
    mapping = {
        "PRESIDENTE": "PRESIDENTE",
        "PRESIDENTE DA REPÚBLICA": "PRESIDENTE",
        "VICE-PRESIDENTE": "VICE_PRESIDENTE",
        "GOVERNADOR": "GOVERNADOR",
        "VICE-GOVERNADOR": "VICE_GOVERNADOR",
        "SENADOR": "SENADOR",
        "1º SUPLENTE": "SUPLENTE",
        "2º SUPLENTE": "SUPLENTE",
        "1° SUPLENTE": "SUPLENTE",
        "2° SUPLENTE": "SUPLENTE",
        "DEPUTADO FEDERAL": "DEPUTADO_FEDERAL",
        "DEPUTADO ESTADUAL": "DEPUTADO_ESTADUAL",
        "DEPUTADO DISTRITAL": "DEPUTADO_ESTADUAL",
    }
    return mapping.get(c, c.replace(" ", "_"))


def filter_mvp_scope(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Mantém Presidente (UF BR ou cargo presidente) e demais cargos do CE."""
    out: list[dict[str, Any]] = []
    for row in rows:
        uf = str(row.get("SG_UF") or row.get("uf") or "").upper().strip()
        cargo_raw = str(row.get("DS_CARGO") or row.get("cargo") or "")
        cargo = normalize_cargo(cargo_raw)
        is_president = cargo == "PRESIDENTE"
        is_ce = uf == "CE"
        # BR.csv do TSE traz Presidente com SG_UF=BR; alguns dumps usam DF/BR
        if is_president and uf in {"BR", "DF", ""}:
            uf = "BR"
            is_president = True
        if is_president or (is_ce and cargo in {
            "GOVERNADOR",
            "SENADOR",
            "DEPUTADO_FEDERAL",
            "DEPUTADO_ESTADUAL",
        }):
            enriched = dict(row)
            enriched["_cargo_norm"] = cargo
            enriched["_uf_norm"] = "BR" if is_president else uf
            out.append(enriched)
    return out
