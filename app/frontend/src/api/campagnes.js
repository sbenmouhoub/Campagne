import { client } from './client'

/**
 * Liste les campagnes, avec des filtres facultatifs.
 *
 * Les filtres vides ne sont pas envoyés : inutile d'encombrer l'URL
 * avec des paramètres nuls.
 */
export async function listerCampagnes({ actif, typeId, recherche } = {}) {
  const params = {}

  if (actif !== null && actif !== undefined) params.actif = actif
  if (typeId) params.type_campagne_id = typeId
  // L'API exige au moins 2 caractères pour la recherche
  if (recherche && recherche.trim().length >= 2) {
    params.recherche = recherche.trim()
  }

  const donnees = await client.get('/campagnes', { params })

  // Filet de sécurité.
  //
  // Si le proxy Vite n'est pas actif (typiquement après un changement
  // de branche sans redémarrage), le serveur renvoie index.html au
  // lieu du JSON. Sans ce contrôle, l'erreur n'apparaîtrait que plus
  // loin, sous la forme d'une page blanche impossible à diagnostiquer.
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
 * Active ou désactive une campagne.
 *
 * Le motif est facultatif, mais il est enregistré dans l'historique :
 * c'est lui qui permettra de répondre plus tard à « pourquoi cette
 * campagne a-t-elle été coupée ? ».
 */
export function activerCampagne(id, actif, motif = null) {
  return client.patch(`/campagnes/${id}/activer`, { actif, motif })
}

/** Historique des changements d'une campagne, du plus récent au plus ancien. */
export function historiqueCampagne(id, limite = 50) {
  return client.get(`/campagnes/${id}/historique`, { params: { limite } })
}
