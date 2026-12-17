import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => ({
  plugins: [react()],
  server: {
    port: 4200,
    // Mirrors the nginx /api proxy used in production.
    proxy: {
      '/api': loadEnv(mode, '.', 'API_').API_PROXY_TARGET ?? 'http://localhost:8000',
    },
    host: true, // bind 0.0.0.0 so the dev server is reachable from outside its Docker container
  },
}))
