import { client } from './client'

/**
 * Liste les campagnes, avec des filtres facultatifs.
 *
 * Les filtres vides ne sont pas envoyés : inutile d'encombrer l'URL
 * avec des paramètres nuls.
 */
export function listerCampagnes({ actif, typeId, recherche } = {}) {
  const params = {}

  if (actif !== null && actif !== undefined) params.actif = actif
  if (typeId) params.type_campagne_id = typeId
  // L'API exige au moins 2 caractères pour la recherche
  if (recherche && recherche.trim().length >= 2) {
    params.recherche = recherche.trim()
  }

  return client.get('/campagnes', { params })
}

/** Détail d'une campagne, avec son ciblage complet. */
export function obtenirCampagne(id) {
  return client.get(`/campagnes/${id}`)
}
