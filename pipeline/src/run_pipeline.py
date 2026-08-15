"""Pipeline completo: TSE candidatos/bens + propostas PDF + Gold Supabase."""

from __future__ import annotations

from .download_tse import run_tse_2026_ingest
from .scrape_propostas import run_scrape
from .transform_silver import run_transform


def main() -> None:
    print("=== 1/3 Ingest TSE candidatos + bens ===")
    run_tse_2026_ingest()
    print("=== 2/3 Scrape propostas (PDFs TSE) ===")
    run_scrape()
    print("=== 3/3 Transform Silver/Gold -> Supabase ===")
    run_transform(push=True, replace=True)
    print("OK")


if __name__ == "__main__":
    main()
