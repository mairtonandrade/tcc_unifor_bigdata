import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { fetchCandidatos } from '../lib/supabase'
import type { GoldCandidato } from '../types'

const CARGOS = [
  '',
  'PRESIDENTE',
  'GOVERNADOR',
  'SENADOR',
  'DEPUTADO_FEDERAL',
  'DEPUTADO_ESTADUAL',
]

function money(v: number) {
  return v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 })
}

export function CandidatosPage() {
  const [params, setParams] = useSearchParams()
  const cargo = params.get('cargo') ?? ''
  const [q, setQ] = useState(params.get('q') ?? '')
  const [rows, setRows] = useState<GoldCandidato[]>([])

  useEffect(() => {
    void fetchCandidatos({ cargo: cargo || undefined, q: q || undefined }).then(setRows)
  }, [cargo, q])

  const title = useMemo(() => (cargo ? cargo.replaceAll('_', ' ') : 'Todos os cargos'), [cargo])

  return (
    <div className="page">
      <h1>Candidatos · {title}</h1>
      <div className="filters">
        <select
          value={cargo}
          onChange={(e) => {
            const next = new URLSearchParams(params)
            if (e.target.value) next.set('cargo', e.target.value)
            else next.delete('cargo')
            setParams(next)
          }}
        >
          {CARGOS.map((c) => (
            <option key={c || 'all'} value={c}>
              {c ? c.replaceAll('_', ' ') : 'Todos os cargos'}
            </option>
          ))}
        </select>
        <input
          placeholder="Buscar nome, número ou partido"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Nome</th>
              <th>Nº</th>
              <th>Cargo</th>
              <th>UF</th>
              <th>Partido</th>
              <th>Patrimônio</th>
              <th>Temas</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((c) => (
              <tr key={c.sq_candidato}>
                <td>
                  <Link to={`/candidatos/${c.sq_candidato}`}>{c.nome_urna}</Link>
                </td>
                <td>{c.numero}</td>
                <td>{c.cargo.replaceAll('_', ' ')}</td>
                <td>{c.uf}</td>
                <td>{c.partido_sigla}</td>
                <td>{money(c.patrimonio_total ?? 0)}</td>
                <td>{(c.temas ?? []).join(', ')}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
