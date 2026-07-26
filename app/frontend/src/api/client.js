import axios from 'axios'

/**
 * Le client HTTP unique de toute l'application.
 *
 * Toute communication avec le backend passe par ici.
 *
 * baseURL vaut '/api/v1' — une adresse RELATIVE, jamais
 * 'http://localhost:8000'. C'est le proxy Vite qui redirige vers le
 * backend en développement, et le serveur web en production.
 * Conséquence : AUCUNE ligne à modifier au moment du déploiement.
 */
export const client = axios.create({
  baseURL: '/api/v1',
  timeout: 15000, // abandonne après 15 secondes sans réponse
  headers: { 'Content-Type': 'application/json' },
})

/**
 * Intercepteur : un filtre par lequel passe CHAQUE réponse du backend.
 *
 * Il a deux rôles :
 *   1. sur un succès  -> renvoyer directement les données (le .data),
 *      pour ne pas avoir à écrire « .data » partout ailleurs ;
 *   2. sur une erreur -> la transformer en message clair en français.
 *      Sans lui, l'utilisateur verrait « Network Error », incompréhensible.
 */
client.interceptors.response.use(
  // 1er cas : la requête a réussi -> on garde juste les données
  (reponse) => reponse.data,

  // 2e cas : la requête a échoué -> on fabrique un message lisible
  (erreur) => {
    let message

    if (erreur.response) {
      // Le serveur a répondu, mais avec un code d'erreur (404, 500...).
      // On traduit chaque code en une phrase compréhensible.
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
      // Le backend n'a pas répondu dans les 15 secondes
      message = 'Le serveur met trop de temps à répondre.'
    } else {
      // Aucune réponse du tout : backend éteint ou réseau coupé
      message = "L'API est injoignable. Vérifie que le backend est démarré."
    }

    // On renvoie une erreur "propre" avec notre message lisible.
    // Reject = on signale l'échec à celui qui a fait l'appel.
    const propre = new Error(message)
    propre.statut = erreur.response?.status
    return Promise.reject(propre)
  },
)
