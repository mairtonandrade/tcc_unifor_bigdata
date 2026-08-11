export type GoldCandidato = {
  sq_candidato: string
  nome_urna: string
  numero: number | null
  cargo: string
  uf: string
  partido_sigla: string | null
  situacao: string | null
  patrimonio_total: number
  qtd_bens: number
  temas: string[]
  enrichment_status: string | null
}

export type RegraTse = {
  chave: string
  titulo: string
  corpo: string
  fonte_url: string | null
}

export type PerfilEleitor = Record<string, number>
