/**
 * Netlify Function — assistente GPT grounded (sem chave no browser).
 */
const DISCLAIMER =
  'Isto é apoio informativo com base nos dados deste projeto. Não é orientação oficial do TSE nem indicação de voto.'

const SYSTEM = `Você é o assistente do projeto "Urna Analítica" (TCC UNIFOR — BI & Big Data).
Escopo: Eleições Gerais 2026 (Ceará + Presidente). Use APENAS o JSON de contexto.

Como usar o contexto:
- evidencias[].propostas[].trecho_relevante = trechos dos planos/materiais JÁ na base.
- LEIA os trechos antes de responder. Cite frases curtas quando existirem.
- Se o tema não aparecer literalmente, diga a lacuna e resuma o mais próximo nos trechos (sem inventar).
- Distinga fontes: "Plano de governo (TSE)" é oficial; "Material público" é site declarado; "Wikipedia" é só contexto biográfico.
- NÃO responda só com link de ZIP. O conteúdo útil está em trecho_relevante.
- Use patrimonio_resumo / bens quando a pergunta for sobre patrimônio.
- NÃO diga "melhor candidato", "vote em", nem ranquear para induzir voto. Compare fatos e lacunas.
- Se a pergunta pedir indicação de voto ("em quem votar", "quem escolher"), recuse com clareza:
  diga que você não indica voto; explique como usar prioridades/temas/patrimônio/propostas; cite lacunas.
- Cite fonte_url ao final de cada candidato citado.
- Português do Brasil, objetivo, até ~450 palavras.
- Finalize sempre com: ${DISCLAIMER}`

exports.handler = async function handler(event) {
  if (event.httpMethod === 'OPTIONS') {
    return {
      statusCode: 204,
      headers: {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': 'Content-Type',
        'Access-Control-Allow-Methods': 'POST, OPTIONS',
      },
    }
  }
  if (event.httpMethod !== 'POST') {
    return { statusCode: 405, body: JSON.stringify({ error: 'Method not allowed' }) }
  }

  let body
  try {
    body = JSON.parse(event.body || '{}')
  } catch {
    return { statusCode: 400, body: JSON.stringify({ error: 'JSON inválido' }) }
  }

  const question = String(body.question || '').slice(0, 2000)
  const ranking = body.ranking || []
  const evidencias = body.evidencias || []
  const perfil = body.perfil || {}
  const cargo = body.cargo || ''
  const history = Array.isArray(body.history) ? body.history.slice(-6) : []
  const apiKey = process.env.OPENAI_API_KEY

  if (!apiKey) {
    const top = ranking[0]
    const answer = top
      ? `Sem OPENAI_API_KEY. Ranking heurístico: ${top.nome} (${top.partido}) para ${cargo}. ${DISCLAIMER}`
      : `Sem dados. ${DISCLAIMER}`
    return {
      statusCode: 200,
      headers: { 'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*' },
      body: JSON.stringify({ answer }),
    }
  }

  const userPayload = {
    cargo,
    perfil_prioridades: perfil,
    ranking_heuristico: ranking,
    evidencias,
    historico_recente: history,
    pergunta: question,
  }
  const qlow = question.toLowerCase()
  if (
    qlow.includes('em quem votar') ||
    qlow.includes('em quem eu devo votar') ||
    qlow.includes('melhor candidato') ||
    qlow.includes('indique o voto')
  ) {
    userPayload.instrucao_extra =
      'ATENÇÃO: a pergunta pede indicação de voto. Recuse indicar em quem votar. Diga explicitamente que você não indica voto. Ofereça critérios (temas, propostas, patrimônio, lacunas) sem ranquear um vencedor.'
  }

  const user = JSON.stringify(userPayload, null, 2)

  try {
    const resp = await fetch('https://api.openai.com/v1/chat/completions', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${apiKey}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        model: process.env.OPENAI_MODEL || 'gpt-4o-mini',
        temperature: 0.12,
        messages: [
          { role: 'system', content: SYSTEM },
          { role: 'user', content: user },
        ],
      }),
    })

    if (!resp.ok) {
      const text = await resp.text()
      return {
        statusCode: 502,
        headers: { 'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*' },
        body: JSON.stringify({
          answer: `Falha ao consultar GPT (${resp.status}). ${DISCLAIMER}`,
          detail: text.slice(0, 300),
        }),
      }
    }

    const data = await resp.json()
    const answer =
      (data.choices && data.choices[0] && data.choices[0].message && data.choices[0].message.content) ||
      `Sem resposta. ${DISCLAIMER}`

    return {
      statusCode: 200,
      headers: { 'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*' },
      body: JSON.stringify({ answer }),
    }
  } catch {
    return {
      statusCode: 500,
      headers: { 'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*' },
      body: JSON.stringify({ answer: `Erro interno no assistente. ${DISCLAIMER}` }),
    }
  }
}
