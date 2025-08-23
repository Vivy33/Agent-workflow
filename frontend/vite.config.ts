import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5174,
    proxy: {
      '/research': {
        target: 'http://localhost:8001',
        changeOrigin: true,
        secure: false
      },
      '/tracing': {
        target: 'http://localhost:8001',
        changeOrigin: true,
        secure: false
      },
      '/chat': {
        target: 'http://localhost:8001',
        changeOrigin: true,
        secure: false
      }
    }
  }
})