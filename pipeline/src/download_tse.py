from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path
from typing import Any
from urllib.request import urlretrieve

from .config import BRONZE_TSE, TSE_BENS_ZIP_URL, TSE_CANDIDATOS_ZIP_URL
from .ingest_tse import filter_mvp_scope, normalize_cargo
from .run_ingest import save_bronze_rows

RAW_DIR = BRONZE_TSE / "raw"


def _download(url: str, dest: Path, force: bool = False) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if force or not dest.exists() or dest.stat().st_size == 0:
        print(f"Baixando {url}")
        urlretrieve(url, dest)
    return dest


def _extract(zip_path: Path, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(out_dir)
    return out_dir


def _read_csv(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="latin-1", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def load_candidatos_ce_br(extract_dir: Path | None = None) -> list[dict[str, Any]]:
    if extract_dir is None:
        zip_path = _download(
            TSE_CANDIDATOS_ZIP_URL, RAW_DIR / "consulta_cand_2026.zip", force=True
        )
        extract_dir = _extract(zip_path, RAW_DIR / "consulta_cand_2026")

    files = [
        extract_dir / "consulta_cand_2026_CE.csv",
        extract_dir / "consulta_cand_2026_BR.csv",
    ]
    rows: list[dict[str, Any]] = []
    for f in files:
        if not f.exists():
            raise FileNotFoundError(f"CSV TSE não encontrado: {f}")
        rows.extend(_read_csv(f))
    return rows


def load_bens_for_candidatos(
    sqs: set[str],
    extract_dir: Path | None = None,
) -> list[dict[str, Any]]:
    if extract_dir is None:
        zip_path = _download(
            TSE_BENS_ZIP_URL, RAW_DIR / "bem_candidato_2026.zip", force=True
        )
        extract_dir = _extract(zip_path, RAW_DIR / "bem_candidato_2026")

    files = [
        extract_dir / "bem_candidato_2026_CE.csv",
        extract_dir / "bem_candidato_2026_BR.csv",
    ]
    bens: list[dict[str, Any]] = []
    for f in files:
        if not f.exists():
            continue
        for row in _read_csv(f):
            sq = str(row.get("SQ_CANDIDATO") or "").strip()
            if sq in sqs:
                bens.append(row)
    return bens


def parse_valor_bem(raw: str | None) -> float:
    if not raw or raw in {"#NULO", "#NE", "-1"}:
        return 0.0
    # TSE usa vírgula decimal
    txt = str(raw).strip().replace(".", "").replace(",", ".")
    try:
        return float(txt)
    except ValueError:
        return 0.0


def run_tse_2026_ingest() -> tuple[Path, list[dict[str, Any]], list[dict[str, Any]]]:
    raw = load_candidatos_ce_br()
    filtered = filter_mvp_scope(raw)
    # Excluir vices e suplentes do card principal
    filtered = [
        r
        for r in filtered
        if r.get("_cargo_norm")
        in {"PRESIDENTE", "GOVERNADOR", "SENADOR", "DEPUTADO_FEDERAL", "DEPUTADO_ESTADUAL"}
    ]
    for row in filtered:
        row["DS_CARGO"] = row["_cargo_norm"]
        row["SG_UF"] = row["_uf_norm"]

    bronze = save_bronze_rows(
        "candidatos_mvp",
        filtered,
        source="tse_dados_abertos",
        url=TSE_CANDIDATOS_ZIP_URL,
    )
    sqs = {str(r.get("SQ_CANDIDATO")) for r in filtered}
    bens = load_bens_for_candidatos(sqs)
    bens_bronze = save_bronze_rows(
        "bens_mvp",
        bens,
        source="tse_dados_abertos",
        url=TSE_BENS_ZIP_URL,
    )
    print(f"Candidatos MVP: {len(filtered)} | Bens: {len(bens)}")
    print(f"Bronze candidatos: {bronze}")
    print(f"Bronze bens: {bens_bronze}")
    return bronze, filtered, bens


if __name__ == "__main__":
    run_tse_2026_ingest()
