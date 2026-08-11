# Design: Eleições 2026 CE — Medalhão + Dash + Assistente GPT

**Data:** 2026-08-11  
**Curso:** Gestão Analítica com BI e Big Data (UNIFOR)  
**Status:** Aprovado

## 1. Objetivo

Sistema de apoio à decisão do eleitor no Ceará nas Eleições Gerais 2026: coleta híbrida (TSE Dados Abertos + scraping de enriquecimento), arquitetura medalhão (Bronze → Silver → Gold) no Supabase, dashboard público no Netlify e assistente GPT (questionário + chat com RAG) para ajudar a escolher candidatos alinhados ao perfil e ao estado.

## 2. Escopo do MVP

### Incluído
- Cargos: **Presidente** (nacional) + no **Ceará**: Governador, Senador (2 vagas), Deputado Federal, Deputado Estadual
- Fontes: TSE Dados Abertos (cadastro, bens, partidos) + scraping de propostas/planos quando disponíveis
- Medalhão no Supabase (Storage + Postgres + pgvector)
- Pipeline Python orquestrado por GitHub Actions
- Dashboard React + Vite no Netlify
- Assistente: questionário ponderado → ranking → chat RAG (GPT via Netlify Function)
- Guia do eleitor com regras TSE 2026 (majoritário/proporcional, turnos, o que se vota)

### Fora do MVP
- Todos os estados; autenticação de usuário; app mobile; notícias em tempo real; orientação jurídica oficial

## 3. Contexto eleitoral (TSE 2026)

- **1º turno:** 4 de outubro de 2026; **2º turno** (se houver): 25 de outubro de 2026
- **Majoritário:** Presidente, Governador, Senador (maioria absoluta no Executivo; Senador = majoritário simples, 2 vagas por UF nesta eleição)
- **Proporcional:** Deputado Federal e Deputado Estadual (cadeiras por partido/federação + mais votados na legenda)
- **Voto:** obrigatório a partir de 18 anos; facultativo 16–17, maiores de 70 e analfabetos
- Fontes de norma: Lei nº 9.504/1997; Resoluções TSE 2026 (ex.: Res. 23.760 calendário; Manual do Eleitor 2026)

O produto **não** substitui canais oficiais do TSE; todo conteúdo de IA leva disclaimer.

## 4. Arquitetura

```
TSE Dados Abertos ──┐
Scraping (propostas) ┼──► Pipeline Python (GitHub Actions)
                     ▼
            Supabase Medalhão
            Bronze (Storage/files)
            Silver (tabelas limpas)
            Gold (analytics + embeddings)
                     │
        ┌────────────┴────────────┐
        ▼                         ▼
 Dash React/Vite            Netlify Function
 (Netlify)                  GPT + RAG + score
```

**Princípios:** TSE manda no cadastro; scraping só enriquece; app consome Gold (e Silver para detalhe); IA grounding em dados recuperados.

## 5. Modelo de dados

### Bronze
- `bronze/tse/` — CSVs oficiais com metadados (`source`, `collected_at`, `checksum`, `url`)
- `bronze/scrape/` — HTML/JSON/PDF de propostas e fontes auxiliares

### Silver (Postgres)
| Tabela | Conteúdo |
|--------|----------|
| `dim_partido` | sigla, nome, federação |
| `dim_cargo` | cargos do MVP |
| `dim_uf` | CE + BR (Presidente) |
| `fato_candidato` | identidade TSE, nome, número, partido, cargo, UF, situação |
| `fato_bem` | bens declarados |
| `fato_proposta` | textos/trechos de plano de governo |
| `fato_coligacao` | coligações/federações quando aplicável |

Chave preferencial: IDs TSE (`sq_candidato` / equivalentes). Upsert idempotente.

### Gold
| Artefato | Uso |
|----------|-----|
| `gold_candidato_resumo` | cards do dash |
| `gold_ranking_partido` | agregações CE |
| `gold_tema_candidato` | temas (saúde, educação, segurança, etc.) |
| `gold_candidato_embedding` | pgvector para RAG |
| Views/textos de regras TSE | guia do eleitor |

### Matching do questionário
Prioridades ponderadas do eleitor × `gold_tema_candidato` + filtro cargo/UF → ranking determinístico; chat usa top-N + RAG.

## 6. Pipeline

1. Ingest TSE → filtro CE + Presidente → Bronze  
2. Scrape enrich → Bronze  
3. Transform Silver (limpeza, tipagem, FKs)  
4. Build Gold (agregações, temas, embeddings)  
5. GitHub Actions: `schedule` + `workflow_dispatch`; falha por etapa sem corromper lote anterior

## 7. Dashboard (páginas)

- Home: totais CE + Presidente  
- Candidatos: busca/filtros  
- Detalhe: bens, propostas, temas  
- Comparar: 2–3 candidatos  
- Guia do eleitor (TSE 2026)  
- Assistente: questionário → ranking → chat  

## 8. Assistente GPT

- OpenAI apenas em Netlify Function (sem chave no browser)
- System prompt: regras TSE + escopo CE + “cite fontes” + disclaimer
- Rate limit; sem persistir PII do eleitor além da sessão (MVP)

## 9. Erros e testes

- TSE/CSV quebrado: mantém Bronze anterior; não promove lote incompleto  
- Scraping falho: `enrichment_status` + UI “proposta não coletada”  
- GPT down: ranking continua; chat com erro amigável  
- Testes: parsers/filtros/score (Python); contratos Silver; smoke front; fixture RAG  

## 10. Entrega acadêmica

- README + docs de arquitetura e fontes  
- Diagrama medalhão  
- Repo GitHub + URL Netlify pública  
- Limitações: propostas podem estar incompletas antes do registro definitivo; IA é auxiliar  

## 11. Decisões aprovadas

| Tema | Escolha |
|------|---------|
| Escopo | A — CE + Presidente |
| Dados | C — Híbrido TSE + scraping |
| Stack | A — Python + React/Vite + GPT Function |
| IA UX | A — Questionário + chat |
| Arquitetura | Opção 1 — Medalhão leve + Supabase |
