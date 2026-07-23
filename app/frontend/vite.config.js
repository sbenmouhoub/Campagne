import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
  ],

  server: {
    port: 5173,

    // ---------------------------------------------------------------
    //  Proxy vers l'API
    //
    //  En développement, deux serveurs tournent en parallèle :
    //      localhost:5173  React
    //      localhost:8000  FastAPI
    //
    //  Le navigateur interdit par défaut les appels d'une origine
    //  vers une autre. Plutôt que de dépendre de CORS, Vite relaie
    //  lui-même les requêtes :
    //
    //      React appelle    /api/v1/campagnes
    //      Vite transmet    localhost:8000/api/v1/campagnes
    //
    //  Conséquence importante : le code React ne connaît JAMAIS
    //  l'adresse du backend. En production, /api pointera vers le
    //  même domaine — aucune ligne à modifier.
    // ---------------------------------------------------------------
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/sante': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
