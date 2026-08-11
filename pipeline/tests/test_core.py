from src.ingest_tse import filter_mvp_scope, normalize_cargo
from src.matching import rank_candidatos, score_candidato


def test_normalize_cargo_presidente():
    assert normalize_cargo("Presidente da República") == "PRESIDENTE"
    assert normalize_cargo("Deputado Federal") == "DEPUTADO_FEDERAL"


def test_filter_keeps_ce_and_president():
    rows = [
        {"SG_UF": "CE", "DS_CARGO": "Deputado Federal"},
        {"SG_UF": "SP", "DS_CARGO": "Deputado Federal"},
        {"SG_UF": "BR", "DS_CARGO": "Presidente"},
        {"SG_UF": "CE", "DS_CARGO": "Vereador"},
    ]
    out = filter_mvp_scope(rows)
    assert len(out) == 2
    assert {r["_uf_norm"] for r in out} == {"CE", "BR"}


def test_score_prefers_aligned_themes():
    perfil = {"saude": 1.0, "educacao": 0.5}
    temas = {"saude": 0.8, "seguranca": 0.2}
    assert score_candidato(perfil, temas) > 0.5


def test_rank_orders_by_score():
    perfil = {"educacao": 1.0}
    cands = [
        {"sq_candidato": "1", "temas": {"saude": 1.0}},
        {"sq_candidato": "2", "temas": {"educacao": 1.0}},
    ]
    ranked = rank_candidatos(perfil, cands)
    assert ranked[0]["sq_candidato"] == "2"
