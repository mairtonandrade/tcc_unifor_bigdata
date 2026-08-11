import type { GoldCandidato, RegraTse } from '../types'

/** Fallback local quando Supabase ainda não está configurado (seed do pipeline). */
export const LOCAL_CANDIDATOS: GoldCandidato[] = [
  {
    sq_candidato: 'CE-GOV-001',
    nome_urna: 'Maria Silva',
    numero: 40,
    cargo: 'GOVERNADOR',
    uf: 'CE',
    partido_sigla: 'EXA',
    situacao: 'APTO',
    patrimonio_total: 530000,
    qtd_bens: 2,
    temas: ['saude', 'educacao'],
    enrichment_status: 'seed',
  },
  {
    sq_candidato: 'CE-SEN-001',
    nome_urna: 'João Souza',
    numero: 123,
    cargo: 'SENADOR',
    uf: 'CE',
    partido_sigla: 'EXB',
    situacao: 'APTO',
    patrimonio_total: 320000,
    qtd_bens: 1,
    temas: ['seguranca', 'infraestrutura'],
    enrichment_status: 'seed',
  },
  {
    sq_candidato: 'CE-DF-001',
    nome_urna: 'Ana Pereira',
    numero: 4040,
    cargo: 'DEPUTADO_FEDERAL',
    uf: 'CE',
    partido_sigla: 'EXA',
    situacao: 'APTO',
    patrimonio_total: 50000,
    qtd_bens: 1,
    temas: ['emprego', 'educacao'],
    enrichment_status: 'seed',
  },
  {
    sq_candidato: 'CE-DE-001',
    nome_urna: 'Carlos Mendes',
    numero: 40111,
    cargo: 'DEPUTADO_ESTADUAL',
    uf: 'CE',
    partido_sigla: 'EXB',
    situacao: 'APTO',
    patrimonio_total: 15000,
    qtd_bens: 1,
    temas: ['infraestrutura', 'meio_ambiente'],
    enrichment_status: 'seed',
  },
  {
    sq_candidato: 'BR-PRES-001',
    nome_urna: 'Pedro Nacional',
    numero: 13,
    cargo: 'PRESIDENTE',
    uf: 'BR',
    partido_sigla: 'EXA',
    situacao: 'APTO',
    patrimonio_total: 1100000,
    qtd_bens: 2,
    temas: ['saude', 'educacao', 'meio_ambiente'],
    enrichment_status: 'seed',
  },
]

export const LOCAL_REGRAS: RegraTse[] = [
  {
    chave: 'calendario_2026',
    titulo: 'Calendário Eleições 2026',
    corpo:
      '1º turno: 4 de outubro de 2026. 2º turno (se houver): 25 de outubro de 2026. Horário: 8h às 17h (Brasília).',
    fonte_url: 'https://www.tse.jus.br/eleicoes/eleicoes-2026',
  },
  {
    chave: 'cargos_ce',
    titulo: 'O que se vota no Ceará',
    corpo:
      'Presidente e Vice, Governador e Vice, dois Senadores, Deputado Federal e Deputado Estadual.',
    fonte_url:
      'https://www.tse.jus.br/comunicacao/noticias/2026/Janeiro/confira-quais-cargos-estarao-em-disputa-nas-eleicoes-2026',
  },
  {
    chave: 'sistema_majoritario',
    titulo: 'Sistema majoritário',
    corpo:
      'Presidente e Governador exigem maioria absoluta (pode haver 2º turno). Senador: majoritário simples (duas vagas por UF nesta eleição).',
    fonte_url: 'https://www.tse.jus.br/eleicoes/eleicoes-2026',
  },
  {
    chave: 'sistema_proporcional',
    titulo: 'Sistema proporcional',
    corpo:
      'Deputados federais e estaduais: cadeiras por partido/federação conforme votação da legenda, preenchidas pelos mais votados.',
    fonte_url: 'https://www.tse.jus.br/eleicoes/eleicoes-2026',
  },
  {
    chave: 'obrigatoriedade_voto',
    titulo: 'Obrigatoriedade do voto',
    corpo:
      'Obrigatório a partir dos 18 anos. Facultativo para 16–17 anos, maiores de 70 e analfabetos.',
    fonte_url: 'https://www.tse.jus.br/eleicoes/arquivos/manual-do-eleitor-2026',
  },
]
