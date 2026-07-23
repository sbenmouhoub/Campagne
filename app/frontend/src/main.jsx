import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

import App from './App.jsx'
import './index.css'

/**
 * Configuration de TanStack Query.
 *
 * staleTime      pendant 30 s, les données sont considérées à jour :
 *                revenir sur la page n'entraîne aucun appel réseau
 * retry          une seule nouvelle tentative en cas d'échec, plutôt
 *                que les 3 par défaut — inutile d'insister si le
 *                backend est arrêté
 * refetchOnWindowFocus  désactivé : recharger à chaque changement
 *                d'onglet est déroutant pour une page de gestion
 */
const clientRequetes = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
})

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <QueryClientProvider client={clientRequetes}>
      <App />
    </QueryClientProvider>
  </StrictMode>,
)
