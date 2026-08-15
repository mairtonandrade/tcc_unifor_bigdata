"""Coleta propostas oficiais do TSE (PDFs de plano de governo).

Fonte: https://cdn.tse.jus.br/estatistica/sead/odsele/proposta_governo/
Arquivos por UF: proposta_governo_2026_{UF}.zip
Nome típico: 2026{UF}{SQ_CANDIDATO}_01.pdf
"""

from __future__ import annotations

import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.request import urlretrieve

from pypdf import PdfReader

from .config import BRONZE_SCRAPE, ROOT
from .themes import extract_themes

TSE_PROPOSTA_UF_URL = (
    "https://cdn.tse.jus.br/estatistica/sead/odsele/proposta_governo/"
    "proposta_governo_2026_{uf}.zip"
)

MVP_UFS = ("CE", "BR")
MAX_PAGES = 120
MAX_CHARS = 100_000
FILENAME_RE = re.compile(r"2026(?P<uf>[A-Z]{2})(?P<sq>\d+)_\d+\.pdf", re.I)
# Sumários do TSE costumam ter muitas linhas com ".... 12"
_TOC_DOTS_RE = re.compile(r"\.{3,}|…")


def _download_zip(uf: str) -> Path:
    out_dir = BRONZE_SCRAPE / "propostas"
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"proposta_governo_2026_{uf}.zip"
    url = TSE_PROPOSTA_UF_URL.format(uf=uf)
    print(f"Baixando propostas {uf}: {url}")
    urlretrieve(url, dest)
    return dest


def _extract_zip(zip_path: Path, uf: str) -> Path:
    out = BRONZE_SCRAPE / "propostas" / uf
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(out)
    return out


def _clean_page(text: str) -> str:
    text = re.sub(r"[ \t]+", " ", text or "")
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text


def _toc_score(text: str) -> float:
    """Quanto maior, mais parece sumário/índice (pouco útil para o chat)."""
    if not text or len(text) < 50:
        return 1.0
    dots = len(_TOC_DOTS_RE.findall(text))
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        return 1.0
    dotted_lines = sum(1 for ln in lines if _TOC_DOTS_RE.search(ln) or re.search(r"\s\d{1,3}\s*$", ln))
    ratio = dotted_lines / max(len(lines), 1)
    return min(1.0, (dots / 40.0) * 0.5 + ratio * 0.7)


def extract_pdf_text(pdf_path: Path) -> tuple[str, int]:
    """Extrai texto priorizando páginas de conteúdo (não só o sumário)."""
    reader = PdfReader(str(pdf_path))
    body: list[str] = []
    toc: list[str] = []
    pages = min(len(reader.pages), MAX_PAGES)
    for i in range(pages):
        try:
            raw = reader.pages[i].extract_text() or ""
        except Exception:
            continue
        page = _clean_page(raw)
        if not page:
            continue
        if _toc_score(page) >= 0.55:
            toc.append(page)
        else:
            body.append(page)

    # Corpo primeiro — é o que o assistente precisa citar.
    parts = body + (toc[:2] if body else toc)
    text = "\n\n".join(parts).strip()
    if len(text) > MAX_CHARS:
        text = (
            text[:MAX_CHARS].rstrip()
            + "\n\n---\n"
            "Este trecho foi resumido para leitura no painel. "
            "A proposta completa continua disponível na fonte oficial (PDF/site)."
        )
    return text, len(reader.pages)


def collect_proposta_files(ufs: tuple[str, ...] = MVP_UFS) -> list[Path]:
    files: list[Path] = []
    for uf in ufs:
        zip_path = _download_zip(uf)
        extract_dir = _extract_zip(zip_path, uf)
        for pdf in extract_dir.rglob("*.pdf"):
            if pdf.name.lower() == "leiame.pdf":
                continue
            files.append(pdf)
    return files


def parse_sq_from_name(name: str) -> str | None:
    m = FILENAME_RE.search(name)
    return m.group("sq") if m else None


def scrape_propostas(ufs: tuple[str, ...] = MVP_UFS) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for pdf in collect_proposta_files(ufs):
        sq = parse_sq_from_name(pdf.name)
        if not sq:
            print(f"Ignorado (nome): {pdf.name}")
            continue
        try:
            texto, n_pages = extract_pdf_text(pdf)
        except Exception as exc:
            print(f"Falha PDF {pdf.name}: {exc}")
            results.append(
                {
                    "sq_candidato": sq,
                    "titulo": "Plano de governo (TSE)",
                    "texto": "",
                    "tema": None,
                    "fonte_url": f"tse://proposta_governo/{pdf.name}",
                    "pdf_path": str(pdf.relative_to(ROOT)),
                    "pages": 0,
                    "temas": {},
                    "enrichment_status": "pdf_error",
                    "error": str(exc),
                }
            )
            continue

        temas = extract_themes(texto)
        results.append(
            {
                "sq_candidato": sq,
                "titulo": "Plano de governo (TSE)",
                "texto": texto,
                "tema": None,
                "fonte_url": (
                    "https://cdn.tse.jus.br/estatistica/sead/odsele/proposta_governo/"
                    f"proposta_governo_2026_{(FILENAME_RE.search(pdf.name).group('uf') if FILENAME_RE.search(pdf.name) else 'XX')}.zip"
                ),
                "pdf_name": pdf.name,
                "pdf_path": str(pdf.relative_to(ROOT)),
                "pages": n_pages,
                "temas": temas,
                "enrichment_status": "ok" if texto else "empty_text",
            }
        )
        print(f"OK {sq} pages={n_pages} chars={len(texto)} temas={list(temas)}")
    return results


def save_bronze(results: list[dict[str, Any]]) -> Path:
    BRONZE_SCRAPE.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = BRONZE_SCRAPE / f"propostas_mvp_{ts}.json"
    # bronze sem texto integral gigante duplicado? manter texto (necessário para silver)
    payload = {
        "source": "tse_proposta_governo",
        "collected_at": ts,
        "row_count": len(results),
        "rows": results,
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Bronze propostas: {out}")
    return out


def run_scrape() -> Path:
    rows = scrape_propostas()
    return save_bronze(rows)


def push_tse_propostas(bronze_path: Path | None = None) -> None:
    """Atualiza só fato_proposta TSE + temas, sem apagar candidatos/bens."""
    from .config import SUPABASE_SERVICE_ROLE_KEY, SUPABASE_URL
    from .transform_silver import latest_bronze, rows_from_bronze

    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        raise RuntimeError("SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY ausentes")

    path = bronze_path or latest_bronze("propostas_mvp", directory=BRONZE_SCRAPE)
    rows = rows_from_bronze(path)
    from supabase import create_client

    client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
    existing = {
        str(r["sq_candidato"])
        for r in (client.table("fato_candidato").select("sq_candidato").execute().data or [])
    }
    updated = 0
    skipped = 0
    for r in rows:
        sq = str(r.get("sq_candidato") or "")
        texto = (r.get("texto") or "").strip()
        if not sq or not texto:
            continue
        if sq not in existing:
            print(f"Skip (fora do MVP/fato_candidato): {sq}")
            skipped += 1
            continue
        # remove só planos TSE deste candidato (mantém fontes externas)
        client.table("fato_proposta").delete().eq("sq_candidato", sq).ilike(
            "titulo", "%Plano de governo%"
        ).execute()
        client.table("fato_proposta").insert(
            {
                "sq_candidato": sq,
                "tema": r.get("tema"),
                "titulo": r.get("titulo") or "Plano de governo (TSE)",
                "texto": texto,
                "fonte_url": r.get("fonte_url"),
            }
        ).execute()
        themes = r.get("temas") or extract_themes(texto)
        for tema, peso in themes.items():
            client.table("gold_tema_candidato").upsert(
                {"sq_candidato": sq, "tema": tema, "peso": float(peso)},
                on_conflict="sq_candidato,tema",
            ).execute()
        tema_list = list(themes.keys()) if isinstance(themes, dict) else []
        client.table("gold_candidato_resumo").update(
            {"enrichment_status": r.get("enrichment_status") or "ok", "temas": tema_list}
        ).eq("sq_candidato", sq).execute()
        updated += 1
        print(f"Atualizado {sq} chars={len(texto)} temas={tema_list}")
    print(f"Propostas TSE atualizadas: {updated} skipped={skipped} ({path})")


if __name__ == "__main__":
    import sys

    out = run_scrape()
    if "--push" in sys.argv:
        push_tse_propostas(out)
