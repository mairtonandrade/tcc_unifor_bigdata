import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { fetchCandidatos } from '../lib/supabase'
import type { GoldCandidato } from '../types'

export function HomePage() {
  const [rows, setRows] = useState<GoldCandidato[]>([])

  useEffect(() => {
    void fetchCandidatos().then(setRows)
  }, [])

  const byCargo = rows.reduce<Record<string, number>>((acc, c) => {
    acc[c.cargo] = (acc[c.cargo] ?? 0) + 1
    return acc
  }, {})

  const partidos = new Set(rows.map((r) => r.partido_sigla).filter(Boolean)).size
  const comProposta = rows.filter((r) =>
    ['ok', 'external_web', 'wikipedia_context'].includes(r.enrichment_status || ''),
  ).length

  return (
    <div className="page">
      <section className="hero-block">
        <p className="eyebrow">TCC UNIFOR · Medalhão · TSE 2026</p>
        <h1>Urna Analítica para o Ceará</h1>
        <p className="lede">
          Dados públicos de candidatos, patrimônio e propostas — organizados para apoiar uma
          escolha mais informada, sem substituir as urnas nem o TSE.
        </p>
        <div className="cta-row">
          <Link className="btn primary" to="/candidatos">
            Explorar candidatos
          </Link>
          <Link className="btn ghost" to="/assistente">
            Abrir assistente
          </Link>
        </div>
      </section>

      <section className="stat-grid">
        <article>
          <span>Candidatos na base</span>
          <strong>{rows.length}</strong>
        </article>
        <article>
          <span>Partidos</span>
          <strong>{partidos}</strong>
        </article>
        <article>
          <span>Com material de proposta</span>
          <strong>{comProposta}</strong>
        </article>
        <article>
          <span>Cargos</span>
          <strong>{Object.keys(byCargo).length}</strong>
        </article>
      </section>

      <section className="panel">
        <h2>Navegar por cargo</h2>
        <ul className="cargo-list">
          {Object.entries(byCargo).map(([cargo, n]) => (
            <li key={cargo}>
              <Link to={`/candidatos?cargo=${cargo}`}>
                {cargo.replaceAll('_', ' ')} <em>{n}</em>
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}
