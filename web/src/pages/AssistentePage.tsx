import { useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { extractRelevantExcerpts, findCandidatesInQuestion } from '../lib/proposalSnippets'
import { fetchBens, fetchCandidatos, fetchPropostas, scoreCandidato } from '../lib/supabase'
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

type Msg = { role: 'user' | 'bot'; text: string }

const WELCOME =
  'Olá. Posso ajudar a comparar candidatos com base nos dados deste projeto (TSE + fontes declaradas). Não indico em quem votar — ajudo a organizar critérios e lacunas de informação.'

export function AssistentePage() {
  const [cargo, setCargo] = useState('PRESIDENTE')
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
  const [messages, setMessages] = useState<Msg[]>([{ role: 'bot', text: WELCOME }])
  const [loading, setLoading] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const threadRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    void fetchCandidatos().then(setAll)
  }, [])

  useEffect(() => {
    threadRef.current?.scrollTo({ top: threadRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages, loading])

  const ranking = useMemo(() => {
    return all
      .filter((c) => c.cargo === cargo)
      .map((c) => ({ ...c, score: scoreCandidato(pesos, c.temas ?? []) }))
      .sort((a, b) => b.score - a.score)
  }, [all, cargo, pesos])

  async function buildEvidencias(q: string, base: GoldCandidato[]) {
    const mentioned = findCandidatesInQuestion(q, all.filter((c) => c.cargo === cargo))
    const byId = new Map<string, GoldCandidato>()
    for (const c of [...mentioned, ...base]) byId.set(c.sq_candidato, c)
    const selected = [...byId.values()].slice(0, 10)
    const evidencias = []
    for (const c of selected) {
      const [props, bens] = await Promise.all([
        fetchPropostas(c.sq_candidato),
        fetchBens(c.sq_candidato),
      ])
      const bensTop = [...bens]
        .sort((a, b) => Number(b.valor || 0) - Number(a.valor || 0))
        .slice(0, 8)
        .map((b) => ({
          tipo: b.tipo,
          descricao: (b.descricao || '').slice(0, 120),
          valor: b.valor,
        }))
      evidencias.push({
        sq_candidato: c.sq_candidato,
        nome: c.nome_urna,
        partido: c.partido_sigla,
        cargo: c.cargo,
        uf: c.uf,
        temas: c.temas,
        patrimonio_total: c.patrimonio_total,
        patrimonio_resumo: {
          total: c.patrimonio_total,
          qtd_bens: c.qtd_bens ?? bens.length,
          principais: bensTop,
        },
        enrichment_status: c.enrichment_status,
        propostas: props.slice(0, 4).map((p) => ({
          titulo: p.titulo,
          fonte_url: p.fonte_url,
          trecho_relevante: extractRelevantExcerpts(p.texto || '', q, 7000),
        })),
      })
    }
    return { selected, evidencias }
  }

  async function ask() {
    const q = question.trim()
    if (!q || loading) return
    setQuestion('')
    setMessages((m) => [...m, { role: 'user', text: q }])
    setLoading(true)
    try {
      const top = ranking.slice(0, 6)
      const { selected, evidencias } = await buildEvidencias(q, top)
      const history = messages
        .filter((m) => m.text !== WELCOME)
        .slice(-6)
        .map((m) => ({ role: m.role === 'user' ? 'user' : 'assistant', content: m.text }))

      const res = await fetch('/.netlify/functions/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question: q,
          cargo,
          perfil: pesos,
          history,
          ranking: selected.map((r) => ({
            nome: r.nome_urna,
            partido: r.partido_sigla,
            score: scoreCandidato(pesos, r.temas ?? []),
            temas: r.temas,
            enrichment_status: r.enrichment_status,
            patrimonio_total: r.patrimonio_total,
          })),
          evidencias,
        }),
      })
      const data = (await res.json()) as { answer?: string }
      setMessages((m) => [
        ...m,
        {
          role: 'bot',
          text:
            data.answer ||
            'Não foi possível obter resposta. Verifique se o chat local está rodando.',
        },
      ])
    } catch {
      setMessages((m) => [
        ...m,
        {
          role: 'bot',
          text:
            'Falha de conexão com o assistente. No ambiente local, inicie `python -m pipeline.src.local_chat_server` e o `npm run dev`.',
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page page-assistant">
      <div className="assistant-top">
        <div>
          <p className="eyebrow">Assistente grounded · sem indução de voto</p>
          <h1>Conversa para apoiar sua decisão</h1>
          <p className="lede">
            Pergunte com base nos planos e fontes da base. O modelo não inventa fatos nem indica
            voto.
          </p>
        </div>
        <button
          type="button"
          className="btn ghost"
          onClick={() => setSidebarOpen((v) => !v)}
        >
          {sidebarOpen ? 'Ocultar prioridades' : 'Mostrar prioridades'}
        </button>
      </div>

      <div className={`assistant-layout ${sidebarOpen ? '' : 'assistant-layout--chat-only'}`}>
        <aside className={`assistant-sidebar ${sidebarOpen ? '' : 'is-collapsed'}`}>
          <section className="panel panel-compact">
            <h2>Seu perfil</h2>
            <label>
              Cargo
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
                  {label} · {Math.round((pesos[key] ?? 0) * 100)}%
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

          <section className="panel panel-compact">
            <h2>Alinhamento heurístico</h2>
            <ol className="rank-list">
              {ranking.slice(0, 6).map((r, i) => (
                <li key={r.sq_candidato}>
                  <div>
                    <span className="muted">#{i + 1}</span>{' '}
                    <Link to={`/candidatos/${r.sq_candidato}`}>{r.nome_urna}</Link>
                    <div className="muted">
                      {r.partido_sigla} · {r.enrichment_status || 'sem enriquecimento'}
                    </div>
                  </div>
                  <strong>{(r.score * 100).toFixed(0)}%</strong>
                </li>
              ))}
              {!ranking.length && <li>Nenhum candidato neste cargo.</li>}
            </ol>
            <p className="notice">
              Score por temas na base — não é pesquisa eleitoral nem recomendação de voto.
            </p>
          </section>
        </aside>

        <section className="chat-shell" aria-label="Conversa com o assistente">
          <div className="chat-header">
            <h2>Pergunte ao modelo</h2>
            <p>
              Respostas com trechos dos planos na base do projeto. Sem inventar e sem indicar
              voto.
            </p>
          </div>

          <div className="chat-thread" ref={threadRef}>
            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`msg-row ${m.role === 'user' ? 'msg-row--user' : 'msg-row--bot'}`}
              >
                <div className={`bubble ${m.role === 'user' ? 'user' : 'bot'}`}>{m.text}</div>
              </div>
            ))}
            {loading && (
              <div className="msg-row msg-row--bot">
                <div className="bubble bot muted">Buscando trechos relevantes nos planos…</div>
              </div>
            )}
          </div>

          <form
            className="chat-compose"
            onSubmit={(e) => {
              e.preventDefault()
              void ask()
            }}
          >
            <textarea
              rows={2}
              placeholder="Ex.: Quais trechos do plano de Flávio Bolsonaro falam de economia ou inflação?"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  void ask()
                }
              }}
            />
            <button
              className="btn primary chat-send"
              type="submit"
              disabled={loading || !question.trim()}
            >
              Enviar
            </button>
          </form>
        </section>
      </div>
    </div>
  )
}
