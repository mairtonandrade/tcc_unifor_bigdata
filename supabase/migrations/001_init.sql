-- Medalhão Eleições 2026 CE — Silver + Gold
create extension if not exists vector;

-- ========== SILVER ==========
create table if not exists dim_partido (
  id bigserial primary key,
  sigla text unique not null,
  nome text,
  federacao text,
  updated_at timestamptz default now()
);

create table if not exists dim_cargo (
  id serial primary key,
  codigo text unique not null,
  nome text not null
);

insert into dim_cargo (codigo, nome) values
  ('PRESIDENTE', 'Presidente'),
  ('GOVERNADOR', 'Governador'),
  ('SENADOR', 'Senador'),
  ('DEPUTADO_FEDERAL', 'Deputado Federal'),
  ('DEPUTADO_ESTADUAL', 'Deputado Estadual')
on conflict (codigo) do nothing;

create table if not exists fato_candidato (
  sq_candidato text primary key,
  nome_urna text not null,
  nome_completo text,
  numero int,
  cargo text not null,
  uf text not null,
  partido_sigla text references dim_partido(sigla),
  situacao text,
  genero text,
  grau_instrucao text,
  ocupacao text,
  data_nascimento date,
  foto_url text,
  enrichment_status text default 'pending',
  fonte text default 'tse',
  collected_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index if not exists idx_candidato_uf_cargo on fato_candidato (uf, cargo);
create index if not exists idx_candidato_partido on fato_candidato (partido_sigla);

create table if not exists fato_bem (
  id bigserial primary key,
  sq_candidato text not null references fato_candidato(sq_candidato) on delete cascade,
  tipo text,
  descricao text,
  valor numeric default 0,
  unique (sq_candidato, tipo, descricao, valor)
);

create table if not exists fato_proposta (
  id bigserial primary key,
  sq_candidato text not null references fato_candidato(sq_candidato) on delete cascade,
  tema text,
  titulo text,
  texto text not null,
  fonte_url text,
  collected_at timestamptz default now()
);

create table if not exists fato_coligacao (
  id bigserial primary key,
  sq_candidato text references fato_candidato(sq_candidato) on delete cascade,
  nome_coligacao text,
  partidos text[]
);

-- ========== GOLD ==========
create table if not exists gold_candidato_resumo (
  sq_candidato text primary key references fato_candidato(sq_candidato) on delete cascade,
  nome_urna text not null,
  numero int,
  cargo text not null,
  uf text not null,
  partido_sigla text,
  situacao text,
  patrimonio_total numeric default 0,
  qtd_bens int default 0,
  temas text[] default '{}',
  enrichment_status text,
  updated_at timestamptz default now()
);

create index if not exists idx_gold_resumo_uf_cargo on gold_candidato_resumo (uf, cargo);

create table if not exists gold_ranking_partido (
  uf text not null,
  cargo text not null,
  partido_sigla text not null,
  qtd_candidatos int default 0,
  patrimonio_medio numeric default 0,
  primary key (uf, cargo, partido_sigla)
);

create table if not exists gold_tema_candidato (
  sq_candidato text not null references fato_candidato(sq_candidato) on delete cascade,
  tema text not null,
  peso numeric not null default 0,
  primary key (sq_candidato, tema)
);

create table if not exists gold_candidato_embedding (
  sq_candidato text primary key references fato_candidato(sq_candidato) on delete cascade,
  content text not null,
  embedding vector(1536),
  updated_at timestamptz default now()
);

create table if not exists gold_regras_tse (
  id serial primary key,
  chave text unique not null,
  titulo text not null,
  corpo text not null,
  fonte_url text
);

insert into gold_regras_tse (chave, titulo, corpo, fonte_url) values
(
  'calendario_2026',
  'Calendário Eleições 2026',
  '1º turno: 4 de outubro de 2026. 2º turno (se houver): 25 de outubro de 2026. Horário: 8h às 17h (Brasília).',
  'https://www.tse.jus.br/eleicoes/eleicoes-2026'
),
(
  'cargos_ce',
  'O que se vota no Ceará',
  'Nas Eleições Gerais o eleitor no CE vota para: Presidente e Vice, Governador e Vice, dois Senadores, Deputado Federal e Deputado Estadual.',
  'https://www.tse.jus.br/comunicacao/noticias/2026/Janeiro/confira-quais-cargos-estarao-em-disputa-nas-eleicoes-2026'
),
(
  'sistema_majoritario',
  'Sistema majoritário',
  'Presidente e Governador: maioria absoluta dos votos válidos (pode haver 2º turno). Senador: majoritário simples — os mais votados preenchem as vagas (nesta eleição, duas vagas por UF).',
  'https://www.tse.jus.br/eleicoes/eleicoes-2026'
),
(
  'sistema_proporcional',
  'Sistema proporcional',
  'Deputados federais e estaduais: cadeiras distribuídas entre partidos/federações conforme votação da legenda e preenchidas pelos mais votados da lista.',
  'https://www.tse.jus.br/eleicoes/eleicoes-2026'
),
(
  'obrigatoriedade_voto',
  'Obrigatoriedade do voto',
  'Voto obrigatório a partir dos 18 anos. Facultativo para 16 e 17 anos, maiores de 70 anos e analfabetos.',
  'https://www.tse.jus.br/eleicoes/arquivos/manual-do-eleitor-2026'
)
on conflict (chave) do update set titulo = excluded.titulo, corpo = excluded.corpo;

-- RLS: leitura pública no Gold (MVP)
alter table gold_candidato_resumo enable row level security;
alter table gold_ranking_partido enable row level security;
alter table gold_tema_candidato enable row level security;
alter table gold_regras_tse enable row level security;
alter table fato_candidato enable row level security;
alter table fato_bem enable row level security;
alter table fato_proposta enable row level security;
alter table dim_partido enable row level security;

create policy "anon read gold_candidato_resumo" on gold_candidato_resumo for select using (true);
create policy "anon read gold_ranking_partido" on gold_ranking_partido for select using (true);
create policy "anon read gold_tema_candidato" on gold_tema_candidato for select using (true);
create policy "anon read gold_regras_tse" on gold_regras_tse for select using (true);
create policy "anon read fato_candidato" on fato_candidato for select using (true);
create policy "anon read fato_bem" on fato_bem for select using (true);
create policy "anon read fato_proposta" on fato_proposta for select using (true);
create policy "anon read dim_partido" on dim_partido for select using (true);
