import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import {
  obtenirCampagne,
  modifierCampagne,
  obtenirReferentiels,
} from '../api/campagnes'
import { Badge } from '../composants/Badge'
import { Chargement, Erreur } from '../composants/Etats'

/**
 * Page dédiée à la MODIFICATION d'une campagne.
 *
 * Adresse : /campagnes/:id/modifier
 * On y modifie les champs simples (nom, description, tag BI, seuil).
 * Le reste (type, langue, produits) sera édité en A2 / A3.
 *
 * Un bouton "← Retour" ramène à la fiche de la campagne.
 */
export function CampagneModifier() {
  const { id } = useParams()
  const campagneId = Number(id)
  const clientRequetes = useQueryClient()

  const [brouillon, setBrouillon] = useState(null)
  const [messageSucces, setMessageSucces] = useState(null)
  const [messageErreur, setMessageErreur] = useState(null)

  // On charge la campagne à modifier
  const { data: campagne, isLoading, error, refetch } = useQuery({
    queryKey: ['campagne', campagneId],
    queryFn: () => obtenirCampagne(campagneId),
  })

  // On charge EN PARALLÈLE les options des menus (langues, listes...).
  // queryKey sans id : ces options sont les mêmes pour toutes les
  // campagnes, elles seront donc mises en cache et réutilisées.
  const { data: referentiels } = useQuery({
    queryKey: ['referentiels'],
    queryFn: obtenirReferentiels,
  })

  // Dès que la campagne est chargée, on remplit le brouillon avec ses valeurs
  useEffect(() => {
    if (campagne) {
      setBrouillon({
        nom: campagne.nom,
        description: campagne.description ?? '',
        tag_bi: campagne.tag_bi,
        seuil_min_contacts: campagne.seuil_min_contacts,
        // langue_id peut être null (« Toutes les langues »)
        langue_id: campagne.langue ? campagne.langue.id : null,
        brevo_liste_id: campagne.liste_brevo.id,
      })
    }
  }, [campagne])

  const enregistrement = useMutation({
    mutationFn: (champs) => modifierCampagne(campagneId, champs),
    onSuccess: () => {
      clientRequetes.invalidateQueries({ queryKey: ['campagne', campagneId] })
      clientRequetes.invalidateQueries({
        queryKey: ['campagne-historique', campagneId],
      })
      clientRequetes.invalidateQueries({ queryKey: ['campagnes'] })
      setMessageSucces('Modifications enregistrées.')
    },
    onError: (err) => setMessageErreur(err.message),
  })

  if (isLoading || !brouillon) {
    return (
      <div className="mx-auto max-w-3xl px-6 py-8">
        <Chargement lignes={6} />
      </div>
    )
  }

  if (error) {
    return (
      <div className="mx-auto max-w-3xl px-6 py-8">
        <Erreur message={error.message} onReessayer={refetch} />
        <div className="mt-4 text-center">
          <Link to="/campagnes" className="text-sm text-marque-600 hover:underline">
            ← Retour à la liste
          </Link>
        </div>
      </div>
    )
  }

  function majBrouillon(champ, valeur) {
    setBrouillon((b) => ({ ...b, [champ]: valeur }))
  }

  function enregistrer() {
    setMessageErreur(null)
    setMessageSucces(null)

    // On n'envoie QUE les champs réellement modifiés
    const champs = {}
    if (brouillon.nom !== campagne.nom) champs.nom = brouillon.nom
    if ((brouillon.description ?? '') !== (campagne.description ?? ''))
      champs.description = brouillon.description
    if (brouillon.tag_bi !== campagne.tag_bi) champs.tag_bi = brouillon.tag_bi
    if (Number(brouillon.seuil_min_contacts) !== campagne.seuil_min_contacts)
      champs.seuil_min_contacts = Number(brouillon.seuil_min_contacts)

    // Langue : comparaison en tenant compte du null (« Toutes »)
    const langueActuelle = campagne.langue ? campagne.langue.id : null
    if (brouillon.langue_id !== langueActuelle)
      champs.langue_id = brouillon.langue_id
    if (brouillon.brevo_liste_id !== campagne.liste_brevo.id)
      champs.brevo_liste_id = brouillon.brevo_liste_id

    if (Object.keys(champs).length === 0) {
      setMessageSucces('Aucune modification à enregistrer.')
      return
    }
    enregistrement.mutate(champs)
  }

  return (
    <div className="mx-auto max-w-3xl px-6 py-8">
      {/* Bouton retour vers la LISTE des campagnes */}
      <Link
        to="/campagnes"
        className="mb-6 inline-block text-sm text-slate-500 transition hover:text-slate-800"
      >
        ← Retour à la liste
      </Link>

      {/* Titre */}
      <div className="flex items-center gap-3">
        <h1 className="text-2xl font-semibold text-slate-900">
          Modifier — {campagne.code}
        </h1>
        <Badge couleur={campagne.type.couleur}>{campagne.type.libelle}</Badge>
      </div>
      <p className="mt-1 text-sm text-slate-500">
        Seuls les champs de base sont modifiables ici.
      </p>

      {/* Messages */}
      {messageSucces && (
        <Bandeau variante="succes" onFermer={() => setMessageSucces(null)}>
          {messageSucces}
        </Bandeau>
      )}
      {messageErreur && (
        <Bandeau variante="erreur" onFermer={() => setMessageErreur(null)}>
          {messageErreur}
        </Bandeau>
      )}

      {/* Le formulaire */}
      <div className="mt-6 space-y-5 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <ChampFormulaire libelle="Nom">
          <input
            type="text"
            value={brouillon.nom}
            onChange={(e) => majBrouillon('nom', e.target.value)}
            className={champStyle}
          />
        </ChampFormulaire>

        <ChampFormulaire libelle="Description">
          <textarea
            rows={3}
            value={brouillon.description}
            onChange={(e) => majBrouillon('description', e.target.value)}
            placeholder="Facultatif"
            className={champStyle}
          />
        </ChampFormulaire>

        {/* --- Menu LANGUE ---
            La valeur du <select> est toujours du TEXTE. On convertit :
            "" -> null (Toutes),  "1" -> 1 (Français). */}
        <ChampFormulaire
          libelle="Langue"
          aide="« Toutes les langues » = aucun filtre de langue (campagnes génériques)."
        >
          <select
            value={brouillon.langue_id ?? ''}
            onChange={(e) =>
              majBrouillon(
                'langue_id',
                e.target.value === '' ? null : Number(e.target.value),
              )
            }
            className={champStyle}
          >
            <option value="">Toutes les langues</option>
            {referentiels?.langues.map((l) => (
              <option key={l.id} value={l.id}>
                {l.libelle_affichage}
              </option>
            ))}
          </select>
        </ChampFormulaire>

        {/* --- Menu LISTE BREVO --- */}
        <ChampFormulaire
          libelle="Liste Brevo"
          aide="La liste de destination où les contacts seront importés."
        >
          <select
            value={brouillon.brevo_liste_id ?? ''}
            onChange={(e) => majBrouillon('brevo_liste_id', Number(e.target.value))}
            className={champStyle}
          >
            {referentiels?.listes_brevo.map((b) => (
              <option key={b.id} value={b.id}>
                {b.list_id_brevo} — {b.nom}
              </option>
            ))}
          </select>
        </ChampFormulaire>

        <ChampFormulaire libelle="Tag BI">
          <input
            type="text"
            value={brouillon.tag_bi}
            onChange={(e) => majBrouillon('tag_bi', e.target.value)}
            className={champStyle}
          />
        </ChampFormulaire>

        <ChampFormulaire
          libelle="Seuil minimum de contacts"
          aide="En dessous de ce nombre de contacts trouvés, aucun envoi n'est fait."
        >
          <input
            type="number"
            min={0}
            value={brouillon.seuil_min_contacts}
            onChange={(e) => majBrouillon('seuil_min_contacts', e.target.value)}
            className={`${champStyle} w-32`}
          />
        </ChampFormulaire>
      </div>

      {/* Boutons */}
      <div className="mt-6 flex items-center gap-3">
        <button
          type="button"
          onClick={enregistrer}
          disabled={enregistrement.isPending}
          className="rounded-lg bg-marque-600 px-5 py-2 text-sm font-medium text-white transition hover:bg-marque-700 disabled:opacity-60"
        >
          {enregistrement.isPending ? 'Enregistrement…' : 'Enregistrer'}
        </button>
        <Link
          to="/campagnes"
          className="text-sm text-slate-500 transition hover:text-slate-800"
        >
          Annuler
        </Link>
      </div>
    </div>
  )
}

/* ------------------------------------------------------------------ */

const champStyle =
  'w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-800 ' +
  'focus:border-marque-500 focus:outline-none focus:ring-2 focus:ring-marque-100'

/** Un champ de formulaire : libellé au-dessus, aide en dessous. */
function ChampFormulaire({ libelle, aide, children }) {
  return (
    <div>
      <label className="mb-1 block text-sm font-medium text-slate-700">
        {libelle}
      </label>
      {children}
      {aide && <p className="mt-1 text-xs text-slate-400">{aide}</p>}
    </div>
  )
}

function Bandeau({ variante, children, onFermer }) {
  const styles =
    variante === 'succes'
      ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
      : 'border-red-200 bg-red-50 text-red-800'
  return (
    <div className={`mt-4 flex items-center justify-between rounded-lg border p-3 text-sm ${styles}`}>
      <span>{children}</span>
      <button type="button" onClick={onFermer} className="ml-3 opacity-70 hover:opacity-100">
        ✕
      </button>
    </div>
  )
}