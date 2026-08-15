"""Mescla propostas externas no Supabase sem apagar o lote TSE."""

from __future__ import annotations

import json
from pathlib import Path

from .config import BRONZE_SCRAPE, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_URL
from .themes import extract_themes
from .transform_silver import latest_bronze, rows_from_bronze


def merge_external(push: bool = True) -> dict:
    path = latest_bronze("propostas_external", directory=BRONZE_SCRAPE)
    rows = rows_from_bronze(path)
    propostas = []
    temas = []
    status_updates = []
    for r in rows:
        sq = str(r.get("sq_candidato") or "")
        texto = (r.get("texto") or "").strip()
        status = r.get("enrichment_status") or "pending"
        if not sq:
            continue
        if texto:
            propostas.append(
                {
                    "sq_candidato": sq,
                    "tema": r.get("tema"),
                    "titulo": r.get("titulo") or "Fonte externa",
                    "texto": texto,
                    "fonte_url": r.get("fonte_url"),
                }
            )
            tw = r.get("temas") or extract_themes(texto)
            for tema, peso in tw.items():
                temas.append({"sq_candidato": sq, "tema": tema, "peso": float(peso)})
        status_updates.append({"sq_candidato": sq, "enrichment_status": status})

    print(f"Externas: propostas={len(propostas)} temas={len(temas)} status={len(status_updates)}")
    if not push:
        return {"propostas": propostas, "temas": temas}

    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        print("Supabase não configurado")
        return {}

    from supabase import create_client

    client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)

    # remove propostas externas anteriores do mesmo sq (mantém TSE)
    for p in propostas:
        client.table("fato_proposta").delete().eq("sq_candidato", p["sq_candidato"]).ilike(
            "titulo", "%público%"
        ).execute()
        client.table("fato_proposta").delete().eq("sq_candidato", p["sq_candidato"]).ilike(
            "titulo", "%Wikipedia%"
        ).execute()
        client.table("fato_proposta").delete().eq("sq_candidato", p["sq_candidato"]).ilike(
            "titulo", "%URLs declaradas%"
        ).execute()
        client.table("fato_proposta").delete().eq("sq_candidato", p["sq_candidato"]).ilike(
            "titulo", "%não localizada%"
        ).execute()
        client.table("fato_proposta").delete().eq("sq_candidato", p["sq_candidato"]).ilike(
            "titulo", "%nao localizada%"
        ).execute()

    if propostas:
        for i in range(0, len(propostas), 50):
            client.table("fato_proposta").insert(propostas[i : i + 50]).execute()
        print(f"Insert fato_proposta: {len(propostas)}")

    if temas:
        for t in temas:
            client.table("gold_tema_candidato").upsert(t, on_conflict="sq_candidato,tema").execute()
        print(f"Upsert temas: {len(temas)}")

    # atualiza gold resumo
    for st in status_updates:
        sq = st["sq_candidato"]
        theme_rows = (
            client.table("gold_tema_candidato").select("tema").eq("sq_candidato", sq).execute().data
        )
        tema_list = [t["tema"] for t in theme_rows]
        client.table("gold_candidato_resumo").update(
            {"enrichment_status": st["enrichment_status"], "temas": tema_list}
        ).eq("sq_candidato", sq).execute()
        client.table("fato_candidato").update(
            {"enrichment_status": st["enrichment_status"]}
        ).eq("sq_candidato", sq).execute()
    print("Gold/status atualizados")
    return {"propostas": propostas, "temas": temas}


if __name__ == "__main__":
    merge_external(push=True)
