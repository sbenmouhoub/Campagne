import { client } from './client'

// Ce fichier contient UN appel par action possible sur les campagnes.
// Chaque fonction correspond à une route du backend (le "miroir" côté front).

/**
 * Récupère la liste des campagnes, avec des filtres facultatifs.
 *
 * On n'ajoute à l'URL que les filtres réellement remplis, pour ne pas
 * l'encombrer de paramètres vides.
 */
export async function listerCampagnes({ actif, typeId, recherche } = {}) {
  const params = {} // les filtres qui seront ajoutés à l'URL

  if (actif !== null && actif !== undefined) params.actif = actif
  if (typeId) params.type_campagne_id = typeId
  // On n'envoie la recherche qu'à partir de 2 caractères (règle du backend)
  if (recherche && recherche.trim().length >= 2) {
    params.recherche = recherche.trim()
  }

  const donnees = await client.get('/campagnes', { params })

  // Filet de sécurité : on attend un tableau. Si le proxy Vite n'est pas
  // actif (ex : après un changement de branche sans redémarrage), le
  // serveur renvoie du HTML au lieu du JSON. On le détecte ici pour
  // afficher un message clair, au lieu d'une page blanche indéchiffrable.
  if (!Array.isArray(donnees)) {
    throw new Error(
      "L'API a renvoyé une réponse inattendue. " +
        'Le backend est-il démarré, et le serveur Vite redémarré ?',
    )
  }

  return donnees
}

/** Détail d'une campagne, avec son ciblage complet. */
export function obtenirCampagne(id) {
  return client.get(`/campagnes/${id}`)
}

/**
 * Active ou désactive une campagne (le bouton ON/OFF).
 *
 * Le motif est facultatif mais enregistré dans l'historique : il
 * permettra plus tard de savoir POURQUOI une campagne a été coupée.
 */
export function activerCampagne(id, actif, motif = null) {
  return client.patch(`/campagnes/${id}/activer`, { actif, motif })
}

/**
 * Modifie les champs simples d'une campagne (nom, description, tag BI,
 * seuil minimum).
 *
 * `champs` ne contient QUE ce qui change (ex : { nom: "..." }). Les
 * champs absents ne sont pas touchés. Chaque champ modifié est tracé
 * dans l'historique côté backend.
 */
export function modifierCampagne(id, champs) {
  return client.put(`/campagnes/${id}`, champs)
}

/** Historique des changements d'une campagne, du plus récent au plus ancien. */
export function historiqueCampagne(id, limite = 50) {
  return client.get(`/campagnes/${id}/historique`, { params: { limite } })
}

/**
 * Aperçu des 2 requêtes SQL générées pour une campagne (sans exécution).
 * Renvoie : { requete_temp, requete_final }
 */
export function apercuSqlCampagne(id) {
  return client.get(`/campagnes/${id}/apercu-sql`)
}

/**
 * Teste une campagne : exécute VRAIMENT la requête sur GTS et renvoie
 * les contacts extraits. AUCUN envoi vers Brevo (test de la requête seule).
 *
 * tout = false : aperçu de 20 contacts ; true : la totalité.
 *
 * Renvoie : { nb_contacts, colonnes, lignes, tronque }
 * Besoin d'un accès GTS (VPN + .env rempli), sinon le backend renvoie 503.
 */
export function testerCampagne(id, tout = false) {
  return client.post(`/campagnes/${id}/tester`, null, { params: { tout } })
}

/**
 * Récupère les options des menus déroulants du formulaire :
 * types de campagne, langues, listes Brevo.
 *
 * Renvoie : { types: [...], langues: [...], listes_brevo: [...] }
 */
export function obtenirReferentiels() {
  return client.get('/referentiels')
}
