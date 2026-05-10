import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  base: '/home-auto/',
  server: {
    proxy: {
      '/home-auto/api': {
        target: 'http://localhost:8000', // Your backend server URL
        changeOrigin: true,              // Ensures the request appears to come from the frontend server
        rewrite: (path) => path.replace(/^\/home-auto\/api/, ''), // Optional: removes '/api' prefix before forwarding
      },
    },
  },
})
