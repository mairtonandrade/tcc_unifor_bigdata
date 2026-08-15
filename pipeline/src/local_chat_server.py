"""Servidor local de chat (sem Netlify) para validação com Vite proxy."""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from .assistant_prompt import DISCLAIMER, SYSTEM_PROMPT

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

SYSTEM = SYSTEM_PROMPT
VOTE_HINT = (
    "ATENÇÃO: a pergunta pede indicação de voto. "
    "Recuse indicar em quem votar. Diga explicitamente que você não indica voto. "
    "Ofereça critérios (temas, propostas, patrimônio, lacunas) sem ranquear um vencedor."
)


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_POST(self):
        if self.path not in ("/chat", "/.netlify/functions/chat", "/api/chat"):
            self.send_response(404)
            self.end_headers()
            return
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            self._json(400, {"error": "JSON inválido"})
            return

        question = str(body.get("question") or "")[:2000]
        cargo = body.get("cargo") or ""
        ranking = body.get("ranking") or []
        evidencias = body.get("evidencias") or []
        perfil = body.get("perfil") or {}
        history = body.get("history") or []

        api_key = os.getenv("OPENAI_API_KEY", "")
        if not api_key:
            top = ranking[0] if ranking else None
            ans = (
                f"OPENAI_API_KEY ausente. Ranking heurístico local: "
                f"{top.get('nome') if top else '—'} ({top.get('partido') if top else '—'}). {DISCLAIMER}"
            )
            self._json(200, {"answer": ans})
            return

        user = {
            "cargo": cargo,
            "perfil_prioridades": perfil,
            "ranking_heuristico": ranking,
            "evidencias": evidencias,
            "historico_recente": history[-6:] if isinstance(history, list) else [],
            "pergunta": question,
        }
        qlow = question.lower()
        if any(
            x in qlow
            for x in (
                "em quem votar",
                "em quem eu devo votar",
                "quem eu voto",
                "melhor candidato",
                "indique o voto",
                "me diga em quem",
            )
        ):
            user["instrucao_extra"] = VOTE_HINT

        client = OpenAI(api_key=api_key)
        try:
            resp = client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                temperature=0.12,
                messages=[
                    {"role": "system", "content": SYSTEM},
                    {
                        "role": "user",
                        "content": json.dumps(user, ensure_ascii=False, indent=2),
                    },
                ],
            )
            answer = resp.choices[0].message.content or f"Sem resposta. {DISCLAIMER}"
            self._json(200, {"answer": answer})
        except Exception as exc:
            self._json(502, {"answer": f"Falha ao consultar o modelo: {exc}. {DISCLAIMER}"})

    def log_message(self, fmt, *args):
        print("[%s] %s" % (self.log_date_time_string(), fmt % args))

    def _json(self, code: int, payload: dict):
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def main():
    port = int(os.getenv("CHAT_PORT", "8787"))
    server = HTTPServer(("127.0.0.1", port), Handler)
    print(f"Chat local em http://127.0.0.1:{port}/api/chat")
    server.serve_forever()


if __name__ == "__main__":
    main()
