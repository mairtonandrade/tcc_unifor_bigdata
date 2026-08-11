import { useEffect, useState } from 'react'
import { fetchRegras } from '../lib/supabase'
import type { RegraTse } from '../types'

export function GuiaPage() {
  const [regras, setRegras] = useState<RegraTse[]>([])

  useEffect(() => {
    void fetchRegras().then(setRegras)
  }, [])

  return (
    <div className="page">
      <h1>Guia do eleitor · TSE 2026</h1>
      <p className="lede">
        Resumo didático com base nas resoluções e no Manual do Eleitor 2026. Confirme sempre
        em{' '}
        <a href="https://www.tse.jus.br/eleicoes/eleicoes-2026" target="_blank" rel="noreferrer">
          tse.jus.br
        </a>
        .
      </p>
      <div className="stack">
        {regras.map((r) => (
          <article key={r.chave} className="panel">
            <h2>{r.titulo}</h2>
            <p>{r.corpo}</p>
            {r.fonte_url && (
              <a href={r.fonte_url} target="_blank" rel="noreferrer">
                Fonte
              </a>
            )}
          </article>
        ))}
      </div>
    </div>
  )
}
