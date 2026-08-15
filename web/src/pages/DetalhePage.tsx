import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { fetchBens, fetchCandidato, fetchPropostas } from '../lib/supabase'
import type { GoldCandidato } from '../types'

type Bem = { tipo: string | null; descricao: string | null; valor: number }
type Proposta = { titulo: string | null; texto: string; fonte_url: string | null }

const TRUNC_MARKERS = [
  '…[texto truncado]',
  '...[texto truncado]',
  '…[truncado]',
  '...[truncado]',
  'Este trecho foi resumido para leitura no painel.',
]

function splitPropostaTexto(texto: string) {
  let clean = texto || ''
  let truncated = false
  for (const marker of TRUNC_MARKERS) {
    const idx = clean.indexOf(marker)
    if (idx >= 0) {
      clean = clean.slice(0, idx).replace(/\n*-*\n*$/, '').trimEnd()
      truncated = true
      break
    }
  }
  // também considera truncamento por tamanho extremo sem marcador
  if (!truncated && clean.length >= 24000) truncated = true
  return { clean, truncated }
}

export function DetalhePage() {
  const { id } = useParams()
  const [c, setC] = useState<GoldCandidato | null>(null)
  const [bens, setBens] = useState<Bem[]>([])
  const [propostas, setPropostas] = useState<Proposta[]>([])
  const [expanded, setExpanded] = useState<Record<number, boolean>>({})

  useEffect(() => {
    if (!id) return
    void fetchCandidato(id).then(setC)
    void fetchBens(id).then(setBens)
    void fetchPropostas(id).then(setPropostas)
    setExpanded({})
  }, [id])

  if (!c) return <div className="page">Candidato não encontrado.</div>

  return (
    <div className="page">
      <p>
        <Link to="/candidatos">← Voltar</Link>
      </p>
      <h1>
        {c.nome_urna} <span className="muted">nº {c.numero}</span>
      </h1>
      <p className="meta-row">
        <span>{c.cargo.replaceAll('_', ' ')}</span>
        <span>{c.uf}</span>
        <span>{c.partido_sigla}</span>
        <span>{c.situacao}</span>
      </p>

      <section className="panel">
        <h2>Patrimônio declarado</h2>
        <p>
          Total:{' '}
          <strong>
            {(c.patrimonio_total ?? 0).toLocaleString('pt-BR', {
              style: 'currency',
              currency: 'BRL',
            })}
          </strong>
        </p>
        <ul>
          {bens.map((b, i) => (
            <li key={i}>
              {b.tipo}: {b.descricao} —{' '}
              {b.valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })}
            </li>
          ))}
          {!bens.length && <li>Sem bens no seed atual.</li>}
        </ul>
      </section>

      <section className="panel">
        <h2>Temas nas propostas</h2>
        <div className="tags">
          {(c.temas ?? []).length ? (
            c.temas.map((t) => <span key={t}>{t}</span>)
          ) : (
            <em className="muted">Proposta ainda não coletada</em>
          )}
        </div>
      </section>

      <section className="panel">
        <h2>Propostas / fontes</h2>
        {propostas.map((p, i) => {
          const { clean, truncated } = splitPropostaTexto(p.texto || '')
          const long = clean.length > 1200
          const isOpen = expanded[i] ?? !long
          return (
            <article key={i} className="proposta-article">
              <h3>{p.titulo || 'Material'}</h3>
              <div className={`proposta-box ${isOpen ? '' : 'collapsed'}`}>{clean}</div>
              {truncated && (
                <div className="notice">
                  <strong>A proposta não termina aqui.</strong> Este painel mostra um trecho para
                  leitura. O documento completo permanece na fonte original.
                  {p.fonte_url ? (
                    <>
                      {' '}
                      <a href={p.fonte_url} target="_blank" rel="noreferrer">
                        Abrir proposta completa
                      </a>
                      .
                    </>
                  ) : null}
                </div>
              )}
              <div className="proposta-actions">
                {long && (
                  <button
                    type="button"
                    className="btn ghost"
                    onClick={() => setExpanded((e) => ({ ...e, [i]: !isOpen }))}
                  >
                    {isOpen ? 'Recolher trecho' : 'Expandir trecho nesta página'}
                  </button>
                )}
                {p.fonte_url && (
                  <a className="btn primary" href={p.fonte_url} target="_blank" rel="noreferrer">
                    Ver documento completo
                  </a>
                )}
              </div>
            </article>
          )
        })}
        {!propostas.length && (
          <p className="muted">Proposta oficial ainda não coletada para este candidato.</p>
        )}
      </section>
    </div>
  )
}
