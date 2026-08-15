/** Extrai trechos de proposta mais relevantes à pergunta do usuário. */
export function extractRelevantExcerpts(
  texto: string,
  question: string,
  maxChars = 7000,
): string {
  const clean = (texto || '')
    .replace(/…\[texto truncado\]/g, '')
    .replace(/\.\.\.\[texto truncado\]/g, '')
    .replace(/…\[truncado\]/g, '')
    .trim()
  if (!clean) return ''
  if (clean.length <= maxChars) return clean

  const q = question
    .toLowerCase()
    .normalize('NFD')
    .replace(/\p{M}/gu, '')
  const extras = [
    'inflacao',
    'economia',
    'economico',
    'juros',
    'preco',
    'precos',
    'custo',
    'renda',
    'salario',
    'emprego',
    'trabalho',
    'fiscal',
    'orcamento',
    'imposto',
    'tribut',
    'banco central',
    'moeda',
    'divida',
    'crescimento',
    'industria',
    'comercio',
    'investimento',
    'saude',
    'educacao',
    'seguranca',
    'infraestrutura',
    'ambiente',
    'patrimonio',
    'bens',
  ]
  const tokens = [
    ...q.split(/[^a-z0-9]+/).filter((t) => t.length > 3),
    ...extras.filter((t) => q.includes(t.slice(0, 6)) || q.includes(t)),
  ]
  const unique = [...new Set(tokens)]

  const paragraphs = clean
    .split(/\n{2,}|\.\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÀ0-9])/)
    .map((p) => p.trim())
    .filter((p) => p.length > 40)
  const scored = paragraphs.map((p) => {
    const pn = p
      .toLowerCase()
      .normalize('NFD')
      .replace(/\p{M}/gu, '')
    let score = 0
    for (const t of unique) {
      if (pn.includes(t)) score += 2
    }
    return { p, score }
  })
  scored.sort((a, b) => b.score - a.score)

  const picked: string[] = []
  let size = 0
  for (const item of scored) {
    if (item.score === 0 && picked.length > 0) break
    if (size + item.p.length > maxChars) continue
    picked.push(item.p)
    size += item.p.length + 2
    if (size >= maxChars * 0.85) break
  }

  if (!picked.length) {
    return clean.slice(0, maxChars)
  }
  const ordered = paragraphs.filter((p) => picked.includes(p)).slice(0, 24)
  let out = ordered.join('\n\n')
  if (out.length > maxChars) out = out.slice(0, maxChars)
  return out
}

export function findCandidatesInQuestion(
  question: string,
  candidatos: Array<{ sq_candidato: string; nome_urna: string }>,
) {
  const q = question
    .toLowerCase()
    .normalize('NFD')
    .replace(/\p{M}/gu, '')
  return candidatos.filter((c) => {
    const nome = c.nome_urna
      .toLowerCase()
      .normalize('NFD')
      .replace(/\p{M}/gu, '')
    if (q.includes(nome) && nome.length > 4) return true
    const parts = nome.split(/\s+/).filter((p) => p.length > 4)
    // evita falso positivo com tokens curtos/genéricos
    return parts.some((p) => q.includes(p))
  })
}
