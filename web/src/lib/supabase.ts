import { createClient, type SupabaseClient } from '@supabase/supabase-js'
import { LOCAL_CANDIDATOS, LOCAL_REGRAS } from '../data/localSeed'
import type { GoldCandidato, RegraTse } from '../types'

const url = import.meta.env.VITE_SUPABASE_URL as string | undefined
const anon = import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined

export const supabaseConfigured = Boolean(url && anon && !url.includes('YOUR_PROJECT'))

export const supabase: SupabaseClient | null = supabaseConfigured
  ? createClient(url!, anon!)
  : null

type SeedFile = {
  candidatos: GoldCandidato[]
  regras: RegraTse[]
  propostas?: Array<{
    sq_candidato: string
    tema: string | null
    titulo: string | null
    texto: string
    fonte_url: string | null
  }>
  bens?: Array<{
    sq_candidato: string
    tipo: string | null
    descricao: string | null
    valor: number
  }>
}

let seedCache: SeedFile | null = null

async function loadSeed(): Promise<SeedFile> {
  if (seedCache) return seedCache
  try {
    const res = await fetch('/data/seed.json')
    if (res.ok) {
      seedCache = (await res.json()) as SeedFile
      return seedCache
    }
  } catch {
    /* fallback abaixo */
  }
  seedCache = { candidatos: LOCAL_CANDIDATOS, regras: LOCAL_REGRAS }
  return seedCache
}

export async function fetchCandidatos(filters?: {
  cargo?: string
  q?: string
}): Promise<GoldCandidato[]> {
  if (supabase) {
    let query = supabase.from('gold_candidato_resumo').select('*')
    if (filters?.cargo) query = query.eq('cargo', filters.cargo)
    const { data, error } = await query.order('nome_urna')
    if (!error && data?.length) {
      return filterLocal(data as GoldCandidato[], filters)
    }
  }
  const seed = await loadSeed()
  return filterLocal(seed.candidatos ?? LOCAL_CANDIDATOS, filters)
}

export async function fetchCandidato(id: string): Promise<GoldCandidato | null> {
  const all = await fetchCandidatos()
  return all.find((c) => c.sq_candidato === id) ?? null
}

export async function fetchRegras(): Promise<RegraTse[]> {
  if (supabase) {
    const { data, error } = await supabase.from('gold_regras_tse').select('*').order('id')
    if (!error && data?.length) return data as RegraTse[]
  }
  const seed = await loadSeed()
  return seed.regras?.length ? seed.regras : LOCAL_REGRAS
}

export async function fetchPropostas(sq: string) {
  if (supabase) {
    const { data, error } = await supabase
      .from('fato_proposta')
      .select('titulo,texto,fonte_url,tema')
      .eq('sq_candidato', sq)
    if (!error && data?.length) return data
  }
  const seed = await loadSeed()
  return (seed.propostas ?? []).filter((p) => p.sq_candidato === sq)
}

export async function fetchBens(sq: string) {
  if (supabase) {
    const { data, error } = await supabase
      .from('fato_bem')
      .select('tipo,descricao,valor')
      .eq('sq_candidato', sq)
    if (!error && data?.length) return data as Array<{
      tipo: string | null
      descricao: string | null
      valor: number
    }>
  }
  const seed = await loadSeed()
  return (seed.bens ?? []).filter((b) => b.sq_candidato === sq)
}

function filterLocal(
  rows: GoldCandidato[],
  filters?: { cargo?: string; q?: string },
): GoldCandidato[] {
  let out = rows
  if (filters?.cargo) out = out.filter((c) => c.cargo === filters.cargo)
  if (filters?.q) {
    const q = filters.q.toLowerCase()
    out = out.filter(
      (c) =>
        c.nome_urna.toLowerCase().includes(q) ||
        String(c.numero ?? '').includes(q) ||
        (c.partido_sigla ?? '').toLowerCase().includes(q),
    )
  }
  return out
}

export function scoreCandidato(
  perfil: Record<string, number>,
  temas: string[],
): number {
  const denom = Object.values(perfil).reduce((a, b) => a + Math.max(0, b), 0)
  if (denom <= 0) return 0
  const set = new Set(temas)
  let numer = 0
  for (const [tema, peso] of Object.entries(perfil)) {
    if (set.has(tema)) numer += Math.max(0, peso)
  }
  return numer / denom
}
