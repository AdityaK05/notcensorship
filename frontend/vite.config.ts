import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The original Host header is kept so the backend's Origin check sees a same-origin request.
const backend = { target: 'http://127.0.0.1:8765', changeOrigin: false }

export default defineConfig({
  plugins: [react()],
  // Built into the Python package so a wheel install serves the web app.
  build: {
    outDir: '../src/notcensorship/static',
    emptyOutDir: true,
    // React's license has to travel with the bundled code.
    license: { fileName: 'third-party-licenses.md' },
  },
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    // Vite otherwise lets any localhost origin read responses, including proxied API data.
    cors: false,
    proxy: { '/api': backend, '/health': backend },
  },
})
