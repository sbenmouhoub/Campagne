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
        // A2-b : type et ses réglages liés
        type_campagne_id: campagne.type.id,
        decalage_jours: campagne.decalage_jours,
        exiger_passage: campagne.exiger_passage,
        exiger_seance: campagne.exiger_seance,
        // A3 : ciblage produits
        mode_produits: campagne.mode_produits,
        groupe_produit_id: campagne.groupe_produit ? campagne.groupe_produit.id : null,
        // produits individuels : on garde la liste de leurs ids
        produits_ids: campagne.produits.map((p) => p.id),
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

  /** Coche ou décoche un produit dans la liste des produits ciblés. */
  function basculerProduit(produitId, coche) {
    setBrouillon((b) => {
      const actuels = b.produits_ids
      const nouveaux = coche
        ? [...actuels, produitId] // on ajoute
        : actuels.filter((id) => id !== produitId) // on retire
      return { ...b, produits_ids: nouveaux }
    })
  }

  /**
   * Changement de TYPE : on applique automatiquement les valeurs par
   * défaut du type choisi (décalage, passage, séance), tout en laissant
   * l'utilisateur les corriger ensuite.
   */
  function changerType(nouveauTypeId) {
    const t = referentiels?.types.find((x) => x.id === nouveauTypeId)
    setBrouillon((b) => ({
      ...b,
      type_campagne_id: nouveauTypeId,
      // Si le type est trouvé, on adopte ses réglages par défaut
      ...(t && {
        decalage_jours: t.decalage_jours_defaut,
        exiger_passage: t.exiger_passage_defaut,
        exiger_seance: t.exiger_seance_defaut,
      }),
    }))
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

    // A2-b : type et réglages liés
    if (brouillon.type_campagne_id !== campagne.type.id)
      champs.type_campagne_id = brouillon.type_campagne_id
    if (Number(brouillon.decalage_jours) !== campagne.decalage_jours)
      champs.decalage_jours = Number(brouillon.decalage_jours)
    if (brouillon.exiger_passage !== campagne.exiger_passage)
      champs.exiger_passage = brouillon.exiger_passage
    if (brouillon.exiger_seance !== campagne.exiger_seance)
      champs.exiger_seance = brouillon.exiger_seance

    // A3 : ciblage produits
    if (brouillon.mode_produits !== campagne.mode_produits)
      champs.mode_produits = brouillon.mode_produits
    const groupeActuel = campagne.groupe_produit ? campagne.groupe_produit.id : null
    if (brouillon.groupe_produit_id !== groupeActuel)
      champs.groupe_produit_id = brouillon.groupe_produit_id

    // Produits : on compare les deux listes (indépendamment de l'ordre)
    const produitsActuels = campagne.produits.map((p) => p.id)
    if (!memesIds(brouillon.produits_ids, produitsActuels))
      champs.produits_ids = brouillon.produits_ids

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
        {/* --- Menu TYPE (change décalage/passage automatiquement) --- */}
        <ChampFormulaire
          libelle="Type"
          aide="Changer le type ajuste automatiquement le décalage et le passage. Vous pouvez ensuite les corriger."
        >
          <select
            value={brouillon.type_campagne_id}
            onChange={(e) => changerType(Number(e.target.value))}
            className={champStyle}
          >
            {referentiels?.types.map((t) => (
              <option key={t.id} value={t.id}>
                {t.libelle}
              </option>
            ))}
          </select>
        </ChampFormulaire>

        {/* Décalage + les 2 cases sur la MÊME ligne.
            items-start = tout est aligné en haut, donc les cases ne
            bougent pas même si le décalage a un texte d'aide en dessous. */}
        <div className="flex flex-wrap items-start gap-8">
          <ChampFormulaire
            libelle="Décalage (jours)"
            aide="+1 = demain · -2 = il y a 2 jours"
          >
            <input
              type="number"
              min={-30}
              max={30}
              value={brouillon.decalage_jours}
              onChange={(e) => majBrouillon('decalage_jours', e.target.value)}
              className={`${champStyle} w-24`}
            />
          </ChampFormulaire>

          <ChampCase
            libelle="Passage requis"
            coche={brouillon.exiger_passage}
            onChange={(v) => majBrouillon('exiger_passage', v)}
          />
          <ChampCase
            libelle="Séance requise"
            coche={brouillon.exiger_seance}
            onChange={(v) => majBrouillon('exiger_seance', v)}
          />
        </div>

        {/* --- Ciblage produits --- */}
        <ChampFormulaire
          libelle="Mode produits"
          aide="INCLURE = seulement ces produits · EXCLURE = tout sauf · AUCUN = pas de filtre produit."
        >
          <select
            value={brouillon.mode_produits}
            onChange={(e) => majBrouillon('mode_produits', e.target.value)}
            className={champStyle}
          >
            <option value="INCLURE">INCLURE (seulement ces produits)</option>
            <option value="EXCLURE">EXCLURE (tout sauf ces produits)</option>
            <option value="AUCUN">AUCUN (pas de filtre produit)</option>
          </select>
        </ChampFormulaire>

        {/* En mode AUCUN, groupe et produits ne servent à rien : on les grise. */}
        {brouillon.mode_produits === 'AUCUN' ? (
          <p className="rounded-lg bg-slate-50 px-3 py-2 text-sm text-slate-400">
            Aucun filtre produit : le groupe et les produits sont ignorés.
          </p>
        ) : (
          <>
            <ChampFormulaire libelle="Groupe de produits">
              <select
                value={brouillon.groupe_produit_id ?? ''}
                onChange={(e) =>
                  majBrouillon(
                    'groupe_produit_id',
                    e.target.value === '' ? null : Number(e.target.value),
                  )
                }
                className={champStyle}
              >
                <option value="">Aucun groupe</option>
                {referentiels?.groupes.map((g) => (
                  <option key={g.id} value={g.id}>
                    {g.nom}
                  </option>
                ))}
              </select>
            </ChampFormulaire>

            <ChampFormulaire
              libelle="Produits ciblés individuellement"
              aide="En plus (ou à la place) du groupe."
            >
              <div className="grid gap-1 rounded-lg border border-slate-200 p-3 sm:grid-cols-2">
                {referentiels?.produits.map((p) => (
                  <label
                    key={p.id}
                    className="flex cursor-pointer items-center gap-2 rounded px-2 py-1 text-sm text-slate-700 hover:bg-slate-50"
                  >
                    <input
                      type="checkbox"
                      checked={brouillon.produits_ids.includes(p.id)}
                      onChange={(e) => basculerProduit(p.id, e.target.checked)}
                      className="h-4 w-4 rounded border-slate-300 text-marque-600 focus:ring-marque-500"
                    />
                    {p.libelle}
                  </label>
                ))}
              </div>
            </ChampFormulaire>
          </>
        )}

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
          aide="« Aucun filtre de langue » = la campagne prend les clients quelle que soit leur langue (campagnes génériques)."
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
            <option value="">Aucun filtre de langue</option>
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

/** Deux listes d'ids contiennent-elles les mêmes éléments (ordre ignoré) ? */
function memesIds(a, b) {
  if (a.length !== b.length) return false
  const ensembleB = new Set(b)
  return a.every((id) => ensembleB.has(id))
}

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

/** Une case à cocher (Oui / Non) avec son libellé.
 *
 * La largeur du bloc et celle du « Oui/Non » sont fixées : cocher ou
 * décocher ne décale donc jamais la mise en page.
 */
function ChampCase({ libelle, coche, onChange }) {
  return (
    <div className="w-40">
      <span className="mb-1 block text-sm font-medium text-slate-700">
        {libelle}
      </span>
      <label className="inline-flex cursor-pointer items-center gap-2">
        <input
          type="checkbox"
          checked={coche}
          onChange={(e) => onChange(e.target.checked)}
          className="h-4 w-4 rounded border-slate-300 text-marque-600 focus:ring-marque-500"
        />
        <span className="inline-block w-8 text-sm text-slate-600">
          {coche ? 'Oui' : 'Non'}
        </span>
      </label>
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