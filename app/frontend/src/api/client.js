import axios from 'axios'

/**
 * Client HTTP unique pour toute l'application.
 *
 * baseURL vaut '/api/v1' — une adresse RELATIVE, jamais absolue.
 * Le proxy Vite s'occupe de la redirection en développement, et le
 * serveur web en production. Aucun code à modifier au déploiement.
 */
export const client = axios.create({
  baseURL: '/api/v1',
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
})

/**
 * Intercepteur de réponse.
 *
 * Deux rôles :
 *   1. renvoyer directement les données, sans le `.data` partout
 *   2. transformer les erreurs techniques en messages lisibles
 *
 * Sans cela, une API arrêtée donnerait « Network Error » à
 * l'utilisateur — incompréhensible. Ici il lira une phrase claire.
 */
client.interceptors.response.use(
  (reponse) => reponse.data,

  (erreur) => {
    let message

    if (erreur.response) {
      // Le serveur a répondu, mais avec un code d'erreur
      const detail = erreur.response.data?.detail
      const codes = {
        401: 'Session expirée, reconnecte-toi.',
        403: "Tu n'as pas les droits nécessaires.",
        404: 'Élément introuvable.',
        422: 'Les données envoyées sont invalides.',
        500: 'Erreur interne du serveur.',
      }
      message =
        (typeof detail === 'string' ? detail : null) ??
        codes[erreur.response.status] ??
        `Erreur ${erreur.response.status}`
    } else if (erreur.code === 'ECONNABORTED') {
      message = 'Le serveur met trop de temps à répondre.'
    } else {
      message = "L'API est injoignable. Vérifie que le backend est démarré."
    }

    const propre = new Error(message)
    propre.statut = erreur.response?.status
    return Promise.reject(propre)
  },
)
