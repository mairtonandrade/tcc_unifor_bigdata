import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/.netlify/functions/chat': {
        target: 'http://127.0.0.1:8787',
        changeOrigin: true,
        rewrite: (path) => path.replace('/.netlify/functions/chat', '/api/chat'),
      },
      '/api/chat': {
        target: 'http://127.0.0.1:8787',
        changeOrigin: true,
      },
    },
  },
})
