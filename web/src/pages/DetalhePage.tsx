import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { fetchBens, fetchCandidato, fetchPropostas } from '../lib/supabase'
import type { GoldCandidato } from '../types'

type Bem = { tipo: string | null; descricao: string | null; valor: number }
type Proposta = { titulo: string | null; texto: string; fonte_url: string | null }

export function DetalhePage() {
  const { id } = useParams()
  const [c, setC] = useState<GoldCandidato | null>(null)
  const [bens, setBens] = useState<Bem[]>([])
  const [propostas, setPropostas] = useState<Proposta[]>([])

  useEffect(() => {
    if (!id) return
    void fetchCandidato(id).then(setC)
    void fetchBens(id).then(setBens)
    void fetchPropostas(id).then(setPropostas)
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
      <p>
        {c.cargo.replaceAll('_', ' ')} · {c.uf} · {c.partido_sigla} · {c.situacao}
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
            <em>Proposta ainda não coletada</em>
          )}
        </div>
      </section>
      <section className="panel">
        <h2>Propostas</h2>
        {propostas.map((p, i) => (
          <article key={i}>
            <h3>{p.titulo || 'Plano'}</h3>
            <p>{p.texto}</p>
            {p.fonte_url && <p className="muted">Fonte: {p.fonte_url}</p>}
          </article>
        ))}
        {!propostas.length && <p className="muted">Proposta não coletada.</p>}
      </section>
    </div>
  )
}
