import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { fetchCandidatos, scoreCandidato } from '../lib/supabase'
import type { GoldCandidato } from '../types'

const TEMAS = [
  ['saude', 'Saúde'],
  ['educacao', 'Educação'],
  ['seguranca', 'Segurança'],
  ['emprego', 'Emprego / economia'],
  ['infraestrutura', 'Infraestrutura'],
  ['meio_ambiente', 'Meio ambiente'],
] as const

const CARGOS = [
  'GOVERNADOR',
  'SENADOR',
  'DEPUTADO_FEDERAL',
  'DEPUTADO_ESTADUAL',
  'PRESIDENTE',
]

export function AssistentePage() {
  const [cargo, setCargo] = useState('GOVERNADOR')
  const [pesos, setPesos] = useState<Record<string, number>>({
    saude: 0.8,
    educacao: 0.7,
    seguranca: 0.5,
    emprego: 0.4,
    infraestrutura: 0.3,
    meio_ambiente: 0.3,
  })
  const [all, setAll] = useState<GoldCandidato[]>([])
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    void fetchCandidatos().then(setAll)
  }, [])

  const ranking = useMemo(() => {
    return all
      .filter((c) => c.cargo === cargo)
      .map((c) => ({ ...c, score: scoreCandidato(pesos, c.temas ?? []) }))
      .sort((a, b) => b.score - a.score)
  }, [all, cargo, pesos])

  async function ask() {
    setLoading(true)
    setAnswer('')
    try {
      const res = await fetch('/.netlify/functions/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question,
          cargo,
          ranking: ranking.slice(0, 5).map((r) => ({
            nome: r.nome_urna,
            partido: r.partido_sigla,
            score: r.score,
            temas: r.temas,
          })),
        }),
      })
      if (!res.ok) {
        // fallback local sem function
        const top = ranking[0]
        setAnswer(
          top
            ? `Com base no seu perfil (modo local), ${top.nome_urna} (${top.partido_sigla}) aparece no topo para ${cargo.replaceAll('_', ' ')} com score ${(top.score * 100).toFixed(0)}%. Isto é um ranqueamento heurístico — não é orientação oficial do TSE. Confira propostas e trajetória antes de decidir.`
            : 'Não há candidatos neste cargo no dataset atual.',
        )
      } else {
        const data = (await res.json()) as { answer: string }
        setAnswer(data.answer)
      }
    } catch {
      const top = ranking[0]
      setAnswer(
        top
          ? `Fallback local: ${top.nome_urna} lidera o alinhamento ao seu perfil neste cargo. Use o guia do eleitor e fontes oficiais para validar.`
          : 'Sem dados para responder.',
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page">
      <h1>Assistente de decisão</h1>
      <p className="lede">
        Defina prioridades → veja o ranking → pergunte em linguagem natural. O assistente é
        auxiliar e pode errar.
      </p>

      <section className="panel">
        <h2>1. Perfil</h2>
        <label>
          Cargo de interesse
          <select value={cargo} onChange={(e) => setCargo(e.target.value)}>
            {CARGOS.map((c) => (
              <option key={c} value={c}>
                {c.replaceAll('_', ' ')}
              </option>
            ))}
          </select>
        </label>
        <div className="sliders">
          {TEMAS.map(([key, label]) => (
            <label key={key}>
              {label}
              <input
                type="range"
                min={0}
                max={1}
                step={0.1}
                value={pesos[key] ?? 0}
                onChange={(e) =>
                  setPesos((p) => ({ ...p, [key]: Number(e.target.value) }))
                }
              />
            </label>
          ))}
        </div>
      </section>

      <section className="panel">
        <h2>2. Ranking</h2>
        <ol className="rank-list">
          {ranking.map((r) => (
            <li key={r.sq_candidato}>
              <Link to={`/candidatos/${r.sq_candidato}`}>{r.nome_urna}</Link>
              <span>
                {r.partido_sigla} · {(r.score * 100).toFixed(0)}%
              </span>
            </li>
          ))}
          {!ranking.length && <li>Nenhum candidato neste cargo.</li>}
        </ol>
      </section>

      <section className="panel">
        <h2>3. Pergunte ao GPT</h2>
        <textarea
          rows={3}
          placeholder="Ex.: Quem combina mais com foco em saúde e educação no Ceará?"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button className="btn primary" type="button" disabled={loading || !question} onClick={ask}>
          {loading ? 'Pensando…' : 'Perguntar'}
        </button>
        {answer && <p className="answer">{answer}</p>}
      </section>
    </div>
  )
}
