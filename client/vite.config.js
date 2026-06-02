import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const API_URL = env.VITE_API_URL || process.env.VITE_API_URL;

  return {
    plugins: [react()],
    define: {
      'import.meta.env.VITE_API_URL': JSON.stringify(API_URL || ''),
    },
    server: {
      port: 5173,
      proxy: {
        '/api': {
          target: API_URL || 'http://localhost:3000',
          changeOrigin: true,
          secure: false,
        }
      }
    }
  }
})
