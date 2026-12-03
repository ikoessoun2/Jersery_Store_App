import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { tanstackRouter } from '@tanstack/router-plugin/vite'
import { resolve } from 'node:path'

const backend = process.env.JERSEY_BACKEND_URL || 'http://127.0.0.1:8000'

export default defineConfig(({ command }) => ({
  plugins: [tailwindcss(), tanstackRouter({ target: 'react', autoCodeSplitting: true }), react()],
  resolve: { dedupe: ['react', 'react-dom'], alias: { '@': resolve(import.meta.dirname, 'src') } },
  server: {
    // Preserve same-origin cookie semantics in development.
    proxy: {
      ...Object.fromEntries(
      ['/api', '/login/', '/token/', '/password-reset/', '/official-docs/', '/frontend-docs/'].map((prefix) => [
        prefix, { target: backend, changeOrigin: true },
      ]),
      ),
      '/ws/communication/': { target: backend, ws: true, changeOrigin: true },
    },
  },
  base: command === 'serve' ? '/' : '/static/dist/',
  build: {
    outDir: resolve(import.meta.dirname, '../backend/static/dist'),
    emptyOutDir: true,
  },
}))
