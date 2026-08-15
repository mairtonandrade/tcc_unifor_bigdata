"""Enriquecimento de propostas/ausências via fontes públicas.

Prioridade:
1) Sites oficiais declarados no TSE (rede_social_candidato)
2) PDFs / sites .gov.br / .org.br / .com.br / linktree
3) Wikipedia (API search + summary) — biografia/contexto, NÃO como plano oficial
4) Lista de URLs declaradas (quando não houver texto útil)
"""

from __future__ import annotations

import csv
import json
import re
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote
from urllib.request import Request, urlopen, urlretrieve

from bs4 import BeautifulSoup

from .config import BRONZE_SCRAPE, BRONZE_TSE, ROOT
from .themes import extract_themes

REDE_ZIP_URL = (
    "https://cdn.tse.jus.br/estatistica/sead/odsele/consulta_cand/"
    "rede_social_candidato_2026.zip"
)
USER_AGENT = "TCC-UNIFOR-UrnaAnalitica/1.0 (pesquisa-academica; contato-local)"
MAX_CHARS = 25000
RICH_STATUS = {"ok", "external_web", "wikipedia_context", "urls_only"}


def _get(url: str, timeout: int = 25) -> bytes:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/json,*/*"})
    with urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _get_text(url: str, timeout: int = 25) -> str:
    return _get(url, timeout=timeout).decode("utf-8", errors="ignore")


def download_rede_social() -> Path:
    raw = BRONZE_TSE / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    zpath = raw / "rede_social_candidato_2026.zip"
    print(f"Baixando redes sociais TSE: {REDE_ZIP_URL}")
    urlretrieve(REDE_ZIP_URL, zpath)
    out = raw / "rede_social_2026"
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zpath, "r") as zf:
        zf.extractall(out)
    return out


def normalize_url(url: str) -> str | None:
    u = (url or "").strip()
    if not u or u in {"#NULO", "#NE"}:
        return None
    if u.upper().startswith("WHATSAPP:"):
        u = u.split(":", 1)[-1].strip()
    if u.upper().startswith("SITE:"):
        u = u.split(":", 1)[-1].strip()
    if "@" in u and "://" not in u and not u.lower().startswith("www."):
        return None
    if not re.match(r"^https?://", u, re.I):
        u = "https://" + u.lstrip("/")
    return u


def load_rede_urls(extract_dir: Path | None = None) -> dict[str, list[str]]:
    if extract_dir is None:
        extract_dir = download_rede_social()
    by_sq: dict[str, list[str]] = {}
    for uf in ("CE", "BR"):
        path = extract_dir / f"rede_social_candidato_2026_{uf}.csv"
        if not path.exists():
            matches = list(extract_dir.rglob(f"rede_social_candidato_2026_{uf}.csv"))
            if not matches:
                continue
            path = matches[0]
        with path.open(encoding="latin-1", newline="") as f:
            for row in csv.DictReader(f, delimiter=";"):
                sq = str(row.get("SQ_CANDIDATO") or "").strip()
                url = normalize_url(row.get("DS_URL") or "")
                if not sq or not url:
                    continue
                by_sq.setdefault(sq, []).append(url)
    # dedupe preserving order
    return {sq: list(dict.fromkeys(urls)) for sq, urls in by_sq.items()}


def _score_url(url: str) -> int:
    u = url.lower()
    score = 0
    if any(x in u for x in (".gov.br", "tse.jus.br")):
        score += 100
    if u.endswith(".pdf") or ".pdf?" in u:
        score += 90
    if any(x in u for x in ("plano", "proposta", "governo", "programa")):
        score += 40
    if any(x in u for x in (".com.br", ".org.br", ".net.br")):
        score += 50
    if "linktr.ee" in u or "biolink" in u:
        score += 30
    if any(
        x in u
        for x in (
            "instagram",
            "facebook",
            "x.com",
            "twitter",
            "tiktok",
            "youtube",
            "kwai",
            "threads",
            "wa.me",
            "whatsapp",
        )
    ):
        score -= 25
    return score


def pick_scrape_targets(urls: list[str], limit: int = 5) -> list[str]:
    ranked = sorted(set(urls), key=_score_url, reverse=True)
    good = [u for u in ranked if _score_url(u) >= 25]
    if good:
        return good[:limit]
    # fallback: tenta redes sociais (texto curto, mas melhor que nada)
    return ranked[: min(2, limit)]


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "svg"]):
        tag.decompose()
    text = soup.get_text("\n", strip=True)
    text = re.sub(r"\n{3,}", "\n\n", text)
    if len(text) > MAX_CHARS:
        text = (
            text[:MAX_CHARS].rstrip()
            + "\n\n---\n"
            "Este trecho foi resumido para leitura no painel. "
            "A proposta completa continua disponível na fonte oficial (PDF/site)."
        )
    return text


def scrape_url(url: str) -> dict[str, Any]:
    try:
        raw = _get(url)
        # PDF binário: pypdf se possível
        if url.lower().endswith(".pdf") or raw[:4] == b"%PDF":
            try:
                from io import BytesIO

                from pypdf import PdfReader

                reader = PdfReader(BytesIO(raw))
                parts = []
                for i, page in enumerate(reader.pages[:40]):
                    parts.append(page.extract_text() or "")
                text = html_to_text("\n".join(parts))
                return {
                    "ok": bool(text and len(text) > 120),
                    "texto": text,
                    "fonte_url": url,
                    "error": None,
                }
            except Exception as exc:
                return {"ok": False, "texto": "", "fonte_url": url, "error": f"pdf:{exc}"}
        text = html_to_text(raw.decode("utf-8", errors="ignore"))
        return {
            "ok": bool(text and len(text) > 120),
            "texto": text,
            "fonte_url": url,
            "error": None,
        }
    except Exception as exc:
        return {"ok": False, "texto": "", "fonte_url": url, "error": str(exc)}


def wikipedia_summary(nome: str, partido: str | None = None) -> dict[str, Any] | None:
    """Busca título na Wikipedia PT e retorna summary."""
    queries = [nome]
    if partido:
        queries.append(f"{nome} {partido}")
    queries.append(f"{nome} político")
    for q in queries:
        try:
            search_url = (
                "https://pt.wikipedia.org/w/api.php"
                f"?action=opensearch&search={quote(q)}&limit=3&namespace=0&format=json"
            )
            data = json.loads(_get_text(search_url))
            titles = data[1] if isinstance(data, list) and len(data) > 1 else []
            for title in titles:
                page_url = f"https://pt.wikipedia.org/api/rest_v1/page/summary/{quote(title.replace(' ', '_'))}"
                raw = json.loads(_get_text(page_url))
                extract = (raw.get("extract") or "").strip()
                if len(extract) < 80:
                    continue
                page = (raw.get("content_urls") or {}).get("desktop", {}).get("page") or page_url
                return {
                    "ok": True,
                    "texto": extract[:MAX_CHARS],
                    "fonte_url": page,
                    "titulo": f"Contexto Wikipedia: {raw.get('title') or title}",
                }
        except Exception:
            continue
    return None


def enrich_candidate(
    item: dict[str, str],
    rede_by_sq: dict[str, list[str]],
    *,
    try_wiki: bool = True,
) -> dict[str, Any]:
    sq = item["sq_candidato"]
    nome = item.get("nome_urna") or ""
    partido = item.get("partido_sigla") or ""
    urls = rede_by_sq.get(sq, [])
    targets = pick_scrape_targets(urls)
    best: dict[str, Any] | None = None

    for url in targets:
        print(f"Scraping {sq} {nome}: {url}")
        time.sleep(0.35)
        scraped = scrape_url(url)
        if scraped["ok"]:
            if best is None or len(scraped["texto"]) > len(best["texto"]):
                best = scraped
            # se já temos texto longo, para
            if best and len(best["texto"]) >= 3000:
                break

    if best:
        temas = extract_themes(best["texto"])
        return {
            "sq_candidato": sq,
            "titulo": "Material público (site/rede declarada no TSE)",
            "texto": best["texto"],
            "tema": None,
            "fonte_url": best["fonte_url"],
            "temas": temas,
            "enrichment_status": "external_web",
            "origem": "rede_tse+web",
            "redes_declaradas": urls[:15],
        }

    if try_wiki:
        wiki = wikipedia_summary(nome, partido or None)
        if wiki and wiki["ok"]:
            print(f"Wikipedia {sq} {nome}")
            time.sleep(0.2)
            temas = extract_themes(wiki["texto"])
            note = (
                "\n\n[Nota: trecho encyclopédico da Wikipedia; "
                "não substitui plano de governo oficial do TSE.]"
            )
            return {
                "sq_candidato": sq,
                "titulo": wiki["titulo"],
                "texto": wiki["texto"] + note,
                "tema": None,
                "fonte_url": wiki["fonte_url"],
                "temas": temas,
                "enrichment_status": "wikipedia_context",
                "origem": "wikipedia",
                "redes_declaradas": urls[:15],
            }

    if urls:
        lista = "\n".join(f"- {u}" for u in urls[:20])
        texto = (
            f"Não foi possível extrair texto de proposta para {nome}. "
            f"URLs declaradas pelo candidato no TSE (rede_social_candidato):\n{lista}"
        )
        return {
            "sq_candidato": sq,
            "titulo": "URLs declaradas no TSE (sem texto extraído)",
            "texto": texto,
            "tema": None,
            "fonte_url": urls[0],
            "temas": {},
            "enrichment_status": "urls_only",
            "origem": "rede_tse_urls",
            "redes_declaradas": urls[:20],
        }

    return {
        "sq_candidato": sq,
        "titulo": "Proposta não localizada",
        "texto": "",
        "tema": None,
        "fonte_url": None,
        "temas": {},
        "enrichment_status": "not_found",
        "origem": "none",
        "redes_declaradas": [],
    }


def enrich_missing(
    missing: list[dict[str, str]],
    rede_by_sq: dict[str, list[str]],
    *,
    try_wiki: bool = True,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for i, item in enumerate(missing, 1):
        print(f"[{i}/{len(missing)}] {item.get('cargo')} {item.get('nome_urna')}")
        results.append(enrich_candidate(item, rede_by_sq, try_wiki=try_wiki))
    return results


def save_bronze(rows: list[dict[str, Any]], prefix: str = "propostas_external") -> Path:
    BRONZE_SCRAPE.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = BRONZE_SCRAPE / f"{prefix}_{ts}.json"
    payload = {
        "source": "tse_rede_social+web+wikipedia",
        "collected_at": ts,
        "row_count": len(rows),
        "rows": rows,
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Bronze external: {out}")
    return out


def _page_all(client, table: str, columns: str) -> list[dict]:
    rows: list[dict] = []
    start = 0
    while True:
        batch = client.table(table).select(columns).range(start, start + 999).execute().data or []
        rows.extend(batch)
        if len(batch) < 1000:
            break
        start += 1000
    return rows


def run_enrich_from_supabase_missing(*, full: bool = True) -> Path:
    """Enriquece candidatos sem material rico no Supabase."""
    import os

    from dotenv import load_dotenv
    from supabase import create_client

    load_dotenv(ROOT / ".env")
    client = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"])
    gold = _page_all(
        client,
        "gold_candidato_resumo",
        "sq_candidato,nome_urna,cargo,uf,partido_sigla,enrichment_status",
    )
    missing = [r for r in gold if r.get("enrichment_status") not in RICH_STATUS]
    # prioriza majoritários
    order = {"PRESIDENTE": 0, "GOVERNADOR": 1, "SENADOR": 2, "DEPUTADO_FEDERAL": 3, "DEPUTADO_ESTADUAL": 4}
    missing.sort(key=lambda r: (order.get(r.get("cargo") or "", 9), r.get("nome_urna") or ""))

    if not full:
        # amostra: majoritários + 80 deps com URL
        rede_preview = load_rede_urls()
        majors = [r for r in missing if r.get("cargo") in {"PRESIDENTE", "GOVERNADOR", "SENADOR"}]
        deps = [r for r in missing if r.get("cargo", "").startswith("DEPUTADO")]
        deps_with = [d for d in deps if pick_scrape_targets(rede_preview.get(str(d["sq_candidato"]), []), 1)]
        missing = majors + deps_with[:80]
        print(f"Modo amostra: {len(missing)} alvos")
    else:
        print(f"Modo completo: {len(missing)} candidatos sem material rico")

    rede = load_rede_urls()
    # Wikipedia para majoritários e para quem tiver qualquer URL (ou nomes compostos)
    rows: list[dict[str, Any]] = []
    for i, item in enumerate(missing, 1):
        sq = str(item["sq_candidato"])
        cargo = item.get("cargo") or ""
        nome = item.get("nome_urna") or ""
        urls = rede.get(sq, [])
        has_url = bool(urls)
        try_wiki = (
            cargo in {"PRESIDENTE", "GOVERNADOR", "SENADOR"}
            or has_url
            or len(nome.split()) >= 2
        )
        print(f"[{i}/{len(missing)}] {cargo} {nome} wiki={try_wiki} urls={len(urls)}")
        rows.append(enrich_candidate(item, rede, try_wiki=try_wiki))
    return save_bronze(rows)


if __name__ == "__main__":
    import sys

    full = "--sample" not in sys.argv
    run_enrich_from_supabase_missing(full=full)
