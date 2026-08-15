import { NavLink } from 'react-router-dom'

const links = [
  ['/', 'Início'],
  ['/candidatos', 'Candidatos'],
  ['/comparar', 'Comparar'],
  ['/guia', 'Guia'],
  ['/assistente', 'Assistente'],
] as const

export function Layout({ children }: { children: React.ReactNode }) {
  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark">UA</span>
          <div>
            <strong>Urna Analítica</strong>
            <p>Eleições 2026 · Ceará + Presidente</p>
          </div>
        </div>
        <nav>
          {links.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === '/'}>
              {label}
            </NavLink>
          ))}
        </nav>
      </header>
      <main>{children}</main>
      <footer className="footer">
        TCC UNIFOR · BI & Big Data · Fontes públicas (TSE e declaradas) · Assistente auxiliar — não
        oficial
      </footer>
    </div>
  )
}
