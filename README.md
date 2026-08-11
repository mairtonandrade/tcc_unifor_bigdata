# TCC UNIFOR — Gestão Analítica com BI e Big Data

## Eleições 2026 · Ceará + Presidente

Apoio à decisão do eleitor: pipeline medalhão (TSE Dados Abertos + scraping de propostas), Supabase, dashboard no Netlify e assistente GPT (questionário + chat).

### Deploy
- **Dashboard:** https://tcc-eleicoes-ce-2026.netlify.app
- **Admin Netlify:** https://app.netlify.com/projects/tcc-eleicoes-ce-2026

### Escopo MVP
- Presidente (nacional)
- Ceará: Governador, Senador, Deputado Federal, Deputado Estadual

### Arquitetura
Bronze (arquivos brutos) → Silver (Postgres limpo) → Gold (analytics + embeddings) → Dash + Assistente.

- Design: [`docs/superpowers/specs/2026-08-11-eleicoes-ce-medalhao-design.md`](docs/superpowers/specs/2026-08-11-eleicoes-ce-medalhao-design.md)
- Plano: [`docs/superpowers/plans/2026-08-11-eleicoes-ce-medalhao.md`](docs/superpowers/plans/2026-08-11-eleicoes-ce-medalhao.md)

### Stack
| Camada | Tecnologia |
|--------|------------|
| Pipeline | Python + GitHub Actions |
| Banco | Supabase (Postgres + Storage + pgvector) |
| Front | React + Vite + TypeScript |
| Deploy | Netlify (site + functions) |
| IA | OpenAI GPT |

### Como rodar
```bash
# Pipeline
python -m venv .venv
.\.venv\Scripts\activate
pip install -r pipeline/requirements.txt
pytest
python -m pipeline.src.run_ingest
python -m pipeline.src.transform_silver

# Web
cd web
npm install
npm run dev
```

### Próximos passos de infra
1. Criar projeto Supabase e executar `supabase/migrations/001_init.sql`
2. Preencher `.env` e no Netlify: `OPENAI_API_KEY`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`
3. `gh auth login` + criar/push do repositório GitHub
4. Configurar `user.name` / `user.email` no git (local) para permitir o primeiro commit
5. Substituir seed didático pelos CSVs oficiais TSE 2026 quando publicados

### Aviso
Este projeto **não** é canal oficial do TSE. O assistente de IA é auxiliar e pode errar; confira sempre nas urnas e em [tse.jus.br](https://www.tse.jus.br/).
