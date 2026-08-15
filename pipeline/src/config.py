from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

BRONZE_DIR = ROOT / "data" / "bronze"
BRONZE_TSE = BRONZE_DIR / "tse"
BRONZE_SCRAPE = BRONZE_DIR / "scrape"

MVP_UF = {"CE", "BR"}
MVP_CARGOS = {
    "PRESIDENTE",
    "PRESIDENTE DA REPÚBLICA",
    "GOVERNADOR",
    "SENADOR",
    "DEPUTADO FEDERAL",
    "DEPUTADO ESTADUAL",
}

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

TSE_CANDIDATOS_ZIP_URL = os.getenv(
    "TSE_CANDIDATOS_ZIP_URL",
    "https://cdn.tse.jus.br/estatistica/sead/odsele/consulta_cand/consulta_cand_2026.zip",
)
TSE_BENS_ZIP_URL = os.getenv(
    "TSE_BENS_ZIP_URL",
    "https://cdn.tse.jus.br/estatistica/sead/odsele/bem_candidato/bem_candidato_2026.zip",
)
