import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { AssistentePage } from './pages/AssistentePage'
import { CandidatosPage } from './pages/CandidatosPage'
import { CompararPage } from './pages/CompararPage'
import { DetalhePage } from './pages/DetalhePage'
import { GuiaPage } from './pages/GuiaPage'
import { HomePage } from './pages/HomePage'
import './App.css'

export default function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/candidatos" element={<CandidatosPage />} />
          <Route path="/candidatos/:id" element={<DetalhePage />} />
          <Route path="/comparar" element={<CompararPage />} />
          <Route path="/guia" element={<GuiaPage />} />
          <Route path="/assistente" element={<AssistentePage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  )
}
