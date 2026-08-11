/**
 * Netlify Function — assistente GPT (sem chave no browser).
 */
exports.handler = async function handler(event) {
  if (event.httpMethod !== 'POST') {
    return { statusCode: 405, body: JSON.stringify({ error: 'Method not allowed' }) }
  }

  let body
  try {
    body = JSON.parse(event.body || '{}')
  } catch {
    return { statusCode: 400, body: JSON.stringify({ error: 'JSON inválido' }) }
  }

  const question = String(body.question || '').slice(0, 1000)
  const ranking = body.ranking || []
  const cargo = body.cargo || ''
  const apiKey = process.env.OPENAI_API_KEY
  const disclaimer =
    'Isto é apoio informativo e não constitui orientação oficial do TSE nem indicação de voto.'

  if (!apiKey) {
    const top = ranking[0]
    const answer = top
      ? `Sem OPENAI_API_KEY configurada. Ranqueamento local: ${top.nome} (${top.partido}) lidera para ${cargo} com score ${Math.round((top.score || 0) * 100)}%. Temas: ${(top.temas || []).join(', ') || '—'}. ${disclaimer}`
      : `Sem dados de ranking. ${disclaimer}`
    return {
      statusCode: 200,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ answer }),
    }
  }

  const system = `Você é um assistente eleitoral educacional para as Eleições Gerais 2026 no Brasil, foco Ceará + Presidente.
Regras:
- Use apenas o contexto fornecido (ranking/temas). Se faltar dado, diga.
- Explique majoritário vs proporcional quando relevante.
- Nunca diga "vote em X"; sugira critérios e alinhamento de propostas.
- Responda em português do Brasil, objetivo.
- Sempre termine com: ${disclaimer}`

  const user = `Cargo: ${cargo}
Ranking (perfil do eleitor):
${JSON.stringify(ranking, null, 2)}

Pergunta: ${question}`

  try {
    const resp = await fetch('https://api.openai.com/v1/chat/completions', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${apiKey}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        model: process.env.OPENAI_MODEL || 'gpt-4o-mini',
        temperature: 0.3,
        messages: [
          { role: 'system', content: system },
          { role: 'user', content: user },
        ],
      }),
    })

    if (!resp.ok) {
      const text = await resp.text()
      return {
        statusCode: 502,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          answer: `Falha ao consultar GPT (${resp.status}). ${disclaimer}`,
          detail: text.slice(0, 300),
        }),
      }
    }

    const data = await resp.json()
    const answer =
      (data.choices && data.choices[0] && data.choices[0].message && data.choices[0].message.content) ||
      `Sem resposta. ${disclaimer}`

    return {
      statusCode: 200,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ answer }),
    }
  } catch (err) {
    return {
      statusCode: 500,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ answer: `Erro interno no assistente. ${disclaimer}` }),
    }
  }
}
