import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// In dev the UI runs on :5173 and forwards /api to the FastAPI backend on :8000,
// so the browser sees one origin and no CORS is needed. In Docker, nginx does the same.
const API_URL = process.env.LUMEN_API_URL ?? 'http://localhost:8000'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: { '/api': API_URL },
  },
})
