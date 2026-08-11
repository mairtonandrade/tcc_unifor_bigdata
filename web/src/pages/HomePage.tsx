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

  return (
    <div className="page">
      <section className="hero-block">
        <p className="eyebrow">Gestão Analítica · Medalhão de dados</p>
        <h1>Escolha informada para as Eleições 2026 no Ceará</h1>
        <p className="lede">
          Explore candidatos, partidos, patrimônio declarado e propostas. Use o assistente
          para cruzar suas prioridades com o perfil dos candidatos.
        </p>
        <div className="cta-row">
          <Link className="btn primary" to="/candidatos">
            Ver candidatos
          </Link>
          <Link className="btn ghost" to="/assistente">
            Assistente GPT
          </Link>
        </div>
      </section>

      <section className="stat-grid">
        <article>
          <span>Candidatos (MVP)</span>
          <strong>{rows.length}</strong>
        </article>
        <article>
          <span>Partidos</span>
          <strong>{partidos}</strong>
        </article>
        <article>
          <span>Cargos cobertos</span>
          <strong>{Object.keys(byCargo).length}</strong>
        </article>
      </section>

      <section className="panel">
        <h2>Por cargo</h2>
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
