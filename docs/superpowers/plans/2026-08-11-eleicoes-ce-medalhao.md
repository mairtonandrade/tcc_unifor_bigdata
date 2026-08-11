# Eleições 2026 CE — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Entregar pipeline medalhão (TSE + scraping) no Supabase, dashboard Netlify (React/Vite) e assistente GPT (questionário + chat RAG) para eleitores do Ceará nas Eleições 2026.

**Architecture:** Bronze (arquivos) → Silver (Postgres) → Gold (analytics + pgvector); ingestão Python via GitHub Actions; front consome Gold via Supabase JS; GPT só em Netlify Function.

**Tech Stack:** Python 3.11+, pytest, pandas/httpx, Supabase (Postgres + Storage + pgvector), React 18 + Vite + TypeScript, Netlify (static + functions), OpenAI API, GitHub Actions.

## Global Constraints

- Escopo MVP: Presidente (BR) + CE (Governador, Senador, Dep. Federal, Dep. Estadual)
- TSE é fonte autoritativa; scraping só enriquece propostas
- Sem chave OpenAI no client
- Disclaimer eleitoral em toda resposta de IA
- Idempotência por ID TSE (upsert)
- Commits frequentes; sem force-push em main

---

## File map

```
/
├── README.md
├── .gitignore
├── .env.example
├── docs/superpowers/specs/2026-08-11-eleicoes-ce-medalhao-design.md
├── docs/superpowers/plans/2026-08-11-eleicoes-ce-medalhao.md
├── pipeline/
│   ├── pyproject.toml / requirements.txt
│   ├── src/
│   │   ├── config.py
│   │   ├── ingest_tse.py
│   │   ├── scrape_propostas.py
│   │   ├── transform_silver.py
│   │   ├── build_gold.py
│   │   ├── embeddings.py
│   │   └── matching.py
│   └── tests/
├── supabase/
│   ├── migrations/001_init.sql
│   └── seed/.gitkeep
├── data/bronze/.gitkeep
├── web/
│   ├── package.json
│   ├── vite.config.ts
│   ├── index.html
│   ├── netlify.toml
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── lib/supabase.ts
│   │   ├── pages/{Home,Candidatos,Detalhe,Comparar,Guia,Assistente}.tsx
│   │   └── components/...
│   └── netlify/functions/{chat.ts,match.ts}
└── .github/workflows/pipeline.yml
```

---

### Task 1: Repositório e scaffold base

**Files:**
- Create: `README.md`, `.gitignore`, `.env.example`, `data/bronze/.gitkeep`

- [ ] **Step 1:** Criar `.gitignore` (`.env`, `node_modules`, `__pycache__`, `.venv`, `data/bronze/**` exceto `.gitkeep`, `dist`)
- [ ] **Step 2:** Criar `.env.example` com `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_ANON_KEY`, `OPENAI_API_KEY`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`
- [ ] **Step 3:** README com objetivo, escopo CE, arquitetura medalhão, como rodar pipeline e web
- [ ] **Step 4:** Commit `chore: scaffold repo TCC eleicoes CE`

---

### Task 2: Schema Supabase (Silver + Gold + pgvector)

**Files:**
- Create: `supabase/migrations/001_init.sql`

- [ ] **Step 1:** Migration com extensões `vector`, tabelas Silver/Gold, índices, RLS read-only anon em Gold

```sql
-- trecho essencial (arquivo completo na implementação)
create extension if not exists vector;

create table dim_partido (
  id bigserial primary key,
  sigla text unique not null,
  nome text,
  federacao text
);

create table fato_candidato (
  sq_candidato text primary key,
  nome_urna text not null,
  numero int,
  cargo text not null,
  uf text not null,
  partido_sigla text references dim_partido(sigla),
  situacao text,
  enrichment_status text default 'pending'
);

create table fato_bem (
  id bigserial primary key,
  sq_candidato text references fato_candidato(sq_candidato),
  tipo text,
  descricao text,
  valor numeric
);

create table fato_proposta (
  id bigserial primary key,
  sq_candidato text references fato_candidato(sq_candidato),
  tema text,
  texto text,
  fonte_url text
);

create table gold_candidato_resumo (
  sq_candidato text primary key,
  nome_urna text,
  numero int,
  cargo text,
  uf text,
  partido_sigla text,
  patrimonio_total numeric,
  temas text[],
  enrichment_status text
);

create table gold_tema_candidato (
  sq_candidato text,
  tema text,
  peso numeric,
  primary key (sq_candidato, tema)
);

create table gold_candidato_embedding (
  sq_candidato text primary key,
  content text,
  embedding vector(1536)
);
```

- [ ] **Step 2:** Aplicar migration via Supabase CLI ou SQL Editor
- [ ] **Step 3:** Commit `feat: add supabase medalhao schema`

---

### Task 3: Pipeline — ingest TSE + testes

**Files:**
- Create: `pipeline/requirements.txt`, `pipeline/src/config.py`, `pipeline/src/ingest_tse.py`, `pipeline/tests/test_ingest_filters.py`

- [ ] **Step 1:** Teste que falha — filtro CE + Presidente

```python
from src.ingest_tse import filter_mvp_scope

def test_filter_keeps_ce_and_president():
    rows = [
        {"SG_UF": "CE", "DS_CARGO": "Deputado Federal"},
        {"SG_UF": "SP", "DS_CARGO": "Deputado Federal"},
        {"SG_UF": "BR", "DS_CARGO": "Presidente"},
    ]
    out = filter_mvp_scope(rows)
    assert len(out) == 2
    assert {r["SG_UF"] for r in out} == {"CE", "BR"}
```

- [ ] **Step 2:** Implementar `filter_mvp_scope` + download/cópia Bronze
- [ ] **Step 3:** `pytest` PASS
- [ ] **Step 4:** Commit `feat: tse ingest with CE+Presidente filter`

---

### Task 4: Transform Silver + matching score

**Files:**
- Create: `pipeline/src/transform_silver.py`, `pipeline/src/matching.py`, `pipeline/tests/test_matching.py`

- [ ] **Step 1:** Teste de score

```python
from src.matching import score_candidato

def test_score_prefers_aligned_themes():
    perfil = {"saude": 1.0, "educacao": 0.5}
    temas = {"saude": 0.8, "seguranca": 0.2}
    assert score_candidato(perfil, temas) > 0.5
```

- [ ] **Step 2:** Implementar upsert Silver e `score_candidato`
- [ ] **Step 3:** pytest PASS + commit `feat: silver upsert and questionnaire scoring`

---

### Task 5: Gold + embeddings + scrape stub

**Files:**
- Create: `pipeline/src/build_gold.py`, `pipeline/src/embeddings.py`, `pipeline/src/scrape_propostas.py`

- [ ] **Step 1:** Agregar patrimônio, temas heurísticos a partir de propostas
- [ ] **Step 2:** Embeddings OpenAI → `gold_candidato_embedding` (skip se sem API key em CI local)
- [ ] **Step 3:** Scraper stub com `enrichment_status` e rate limit / robots-aware
- [ ] **Step 4:** Commit `feat: gold layer and proposal scrape stub`

---

### Task 6: GitHub Actions workflow

**Files:**
- Create: `.github/workflows/pipeline.yml`

- [ ] **Step 1:** Workflow `workflow_dispatch` + cron semanal; secrets Supabase/OpenAI
- [ ] **Step 2:** Commit `ci: add pipeline github action`

---

### Task 7: App React — shell e páginas

**Files:**
- Create: `web/` Vite React TS project + páginas listadas no file map

- [ ] **Step 1:** `npm create vite@latest web -- --template react-ts`
- [ ] **Step 2:** Supabase client + Home/Candidatos/Detalhe/Comparar/Guia
- [ ] **Step 3:** Commit `feat: netlify-ready dashboard shell`

---

### Task 8: Assistente (match + chat functions)

**Files:**
- Create: `web/netlify/functions/match.ts`, `web/netlify/functions/chat.ts`, página `Assistente.tsx`

- [ ] **Step 1:** `match` — recebe perfil, consulta Gold, devolve top-N com scores
- [ ] **Step 2:** `chat` — RAG (similaridade) + GPT + disclaimer
- [ ] **Step 3:** UI questionário → ranking → chat
- [ ] **Step 4:** Commit `feat: gpt assistant questionnaire and chat`

---

### Task 9: Deploy Netlify + smoke

**Files:**
- Create: `web/netlify.toml`

- [ ] **Step 1:** `netlify.toml` build `web`, functions dir, redirects SPA
- [ ] **Step 2:** Deploy produção; configurar env vars
- [ ] **Step 3:** Smoke: Home carrega; listagem CE; assistente responde fixture
- [ ] **Step 4:** Commit `chore: netlify config and deploy notes`

---

### Task 10: Docs acadêmicas finais

- [ ] **Step 1:** Atualizar README com URL Netlify, diagrama, limitações, fontes TSE
- [ ] **Step 2:** Commit `docs: academic delivery notes`

---

## Spec coverage check

| Spec | Task |
|------|------|
| Medalhão Bronze/Silver/Gold | 2–5 |
| TSE + scraping híbrido | 3, 5 |
| Escopo CE + Presidente | 3 |
| Dash Netlify | 7, 9 |
| Questionário + chat GPT | 8 |
| Regras TSE no produto | 7 (Guia) + 8 (prompt) |
| Erros/idempotência | 3–5 |
| Entrega acadêmica | 1, 10 |
