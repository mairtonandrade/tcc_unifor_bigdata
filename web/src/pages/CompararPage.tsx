import { useEffect, useState } from 'react'
import { fetchCandidatos } from '../lib/supabase'
import type { GoldCandidato } from '../types'

export function CompararPage() {
  const [all, setAll] = useState<GoldCandidato[]>([])
  const [a, setA] = useState('')
  const [b, setB] = useState('')
  const [c, setC] = useState('')

  useEffect(() => {
    void fetchCandidatos().then((rows) => {
      setAll(rows)
      if (rows[0]) setA(rows[0].sq_candidato)
      if (rows[1]) setB(rows[1].sq_candidato)
    })
  }, [])

  const selected = [a, b, c]
    .filter(Boolean)
    .map((id) => all.find((x) => x.sq_candidato === id))
    .filter(Boolean) as GoldCandidato[]

  return (
    <div className="page">
      <h1>Comparar candidatos</h1>
      <div className="filters">
        {[setA, setB, setC].map((set, i) => (
          <select
            key={i}
            value={[a, b, c][i]}
            onChange={(e) => set(e.target.value)}
          >
            <option value="">—</option>
            {all.map((cand) => (
              <option key={cand.sq_candidato} value={cand.sq_candidato}>
                {cand.nome_urna} ({cand.cargo})
              </option>
            ))}
          </select>
        ))}
      </div>
      <div className="compare-grid">
        {selected.map((cand) => (
          <article key={cand.sq_candidato} className="panel">
            <h2>{cand.nome_urna}</h2>
            <p>
              {cand.partido_sigla} · nº {cand.numero}
            </p>
            <p>{cand.cargo.replaceAll('_', ' ')}</p>
            <p>
              Patrimônio:{' '}
              {cand.patrimonio_total.toLocaleString('pt-BR', {
                style: 'currency',
                currency: 'BRL',
              })}
            </p>
            <p>Temas: {(cand.temas ?? []).join(', ') || '—'}</p>
          </article>
        ))}
      </div>
    </div>
  )
}
