# Validação local (sem Netlify)

## 1) Chat (terminal A)
```bash
cd c:\projetos\tcc_unifor_bigdata
.\.venv\Scripts\python -m pipeline.src.local_chat_server
```

## 2) Front (terminal B)
```bash
cd c:\projetos\tcc_unifor_bigdata\web
npm run dev
```

Abra: http://127.0.0.1:5173

## Pipeline de propostas
```bash
# PDFs oficiais TSE
python -m pipeline.src.scrape_propostas
python -m pipeline.src.transform_silver

# Fontes extras (redes TSE + sites + Wikipedia)
python -m pipeline.src.enrich_external
python -m pipeline.src.merge_external
```

Quando quiser publicar no Netlify, avise.
