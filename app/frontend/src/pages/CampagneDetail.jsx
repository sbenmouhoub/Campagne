import { useParams, useNavigate, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import { obtenirCampagne, historiqueCampagne } from '../api/campagnes'
import { Badge } from '../composants/Badge'
import { Interrupteur } from '../composants/Interrupteur'
import { Chargement, Erreur } from '../composants/Etats'

/**
 * Fiche détail d'une campagne — en LECTURE SEULE.
 *
 * S'affiche à /campagnes/:id. Elle montre tout le ciblage et
 * l'historique. La modification se fait sur une PAGE DÉDIÉE
 * (/campagnes/:id/modifier), accessible par le bouton "Modifier".
 */
export function CampagneDetail() {
  const { id } = useParams()
  const campagneId = Number(id)
  const navigate = useNavigate()

  // 1re requête : le détail de la campagne
  const { data: campagne, isLoading, error, refetch } = useQuery({
    queryKey: ['campagne', campagneId],
    queryFn: () => obtenirCampagne(campagneId),
  })

  // 2e requête : l'historique (en parallèle)
  const { data: historique } = useQuery({
    queryKey: ['campagne-historique', campagneId],
    queryFn: () => historiqueCampagne(campagneId),
  })

  if (isLoading) {
    return (
      <div className="mx-auto max-w-4xl px-6 py-8">
        <Chargement lignes={8} />
      </div>
    )
  }

  if (error) {
    return (
      <div className="mx-auto max-w-4xl px-6 py-8">
        <Erreur message={error.message} onReessayer={refetch} />
        <div className="mt-4 text-center">
          <Link to="/campagnes" className="text-sm text-marque-600 hover:underline">
            ← Retour à la liste
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-4xl px-6 py-8">
      {/* Bouton retour */}
      <button
        type="button"
        onClick={() => navigate('/campagnes')}
        className="mb-6 text-sm text-slate-500 transition hover:text-slate-800"
      >
        ← Retour à la liste
      </button>

      {/* ---- BLOC 1 : EN-TÊTE ---- */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold text-slate-900">
              {campagne.code}
            </h1>
            <Badge couleur={campagne.type.couleur}>{campagne.type.libelle}</Badge>
          </div>
          <p className="mt-1 text-slate-500">{campagne.nom}</p>
          {campagne.description && (
            <p className="mt-2 max-w-xl text-sm text-slate-400">
              {campagne.description}
            </p>
          )}
        </div>

        {/* État ON/OFF (lecture seule). La modification se fait depuis
            le tableau, via le bouton "Modifier". */}
        <div className="flex flex-col items-center gap-1">
          <Interrupteur actif={campagne.actif} libelle={`État de ${campagne.code}`} />
          <span
            className={`text-xs font-medium ${
              campagne.actif ? 'text-emerald-600' : 'text-slate-400'
            }`}
          >
            {campagne.actif ? 'ON' : 'OFF'}
          </span>
        </div>
      </div>

      {/* ---- BLOC 2 : CIBLAGE ---- */}
      <Section titre="Ciblage">
        <Champ libelle="Type">
          {campagne.type.libelle} · {campagne.sens_decalage}
        </Champ>
        <Champ libelle="Langue">
          {campagne.langue
            ? campagne.langue.libelle_affichage
            : 'Aucun filtre de langue'}
        </Champ>
        <Champ libelle="Ciblage produits">
          {explicationMode(campagne.mode_produits)}
        </Champ>
        <Champ libelle="Groupe de produits">
          {campagne.groupe_produit
            ? campagne.groupe_produit.nom
            : 'Aucun groupe'}
        </Champ>
        <Champ libelle="Séance">
          {campagne.exiger_seance
            ? 'Uniquement les produits avec un horaire de visite (exclut cartes cadeaux, abonnements…)'
            : 'Tous les produits, avec ou sans horaire'}
        </Champ>
        <Champ libelle="Passage">
          {campagne.exiger_passage
            ? 'Uniquement les clients réellement venus (scan au contrôle d’accès)'
            : 'Pas de vérification de présence'}
        </Champ>

        <div className="pt-2">
          <p className="mb-2 text-sm font-medium text-slate-700">
            {campagne.mode_produits === 'EXCLURE' ? 'Produits exclus' : 'Produits ciblés'}{' '}
            ({campagne.produits_effectifs.length})
          </p>
          {campagne.produits_effectifs.length === 0 ? (
            <p className="text-sm text-slate-400">Aucun produit spécifique.</p>
          ) : (
            <ul className="grid gap-1 sm:grid-cols-2">
              {campagne.produits_effectifs.map((p) => (
                <li
                  key={p.id}
                  className="flex items-center gap-2 rounded-md bg-slate-50 px-3 py-1.5 text-sm text-slate-700"
                >
                  <span className="text-slate-400">•</span>
                  {p.libelle}
                </li>
              ))}
            </ul>
          )}
        </div>
      </Section>

      {/* ---- BLOC 3 : ENVOI BREVO ---- */}
      <Section titre="Envoi Brevo">
        <Champ libelle="Liste Brevo">
          {campagne.liste_brevo.list_id_brevo} — {campagne.liste_brevo.nom}
        </Champ>
        <Champ libelle="Tag BI">{campagne.tag_bi}</Champ>
        <Champ libelle="Vider la liste avant">
          {campagne.vider_liste_avant ? 'Oui' : 'Non'}
        </Champ>
        <Champ libelle="Seuil minimum de contacts">
          {campagne.seuil_min_contacts}
        </Champ>
      </Section>

      {/* ---- BLOC 4 : HISTORIQUE ---- */}
      <Section titre="Historique des changements">
        {!historique || historique.length === 0 ? (
          <p className="text-sm text-slate-400">Aucun changement enregistré.</p>
        ) : (
          <ul className="divide-y divide-slate-100">
            {historique.map((h) => (
              <li key={h.id} className="flex flex-wrap items-center gap-3 py-2 text-sm">
                <span className="w-32 shrink-0 text-slate-400">
                  {formaterDate(h.horodatage)}
                </span>
                <Badge variante={couleurAction(h.action)}>{h.action}</Badge>
                {h.champ && (
                  <span className="text-slate-600">
                    {h.champ} : {h.ancienne_valeur} → {h.nouvelle_valeur}
                  </span>
                )}
                {h.motif && <span className="text-slate-400">· {h.motif}</span>}
              </li>
            ))}
          </ul>
        )}
      </Section>
    </div>
  )
}

/* ------------------------------------------------------------------ */

function Section({ titre, children }) {
  return (
    <section className="mt-8 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-slate-500">
        {titre}
      </h2>
      <div className="space-y-3">{children}</div>
    </section>
  )
}

function Champ({ libelle, children }) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <span className="w-48 shrink-0 text-sm text-slate-500">{libelle}</span>
      <span className="text-sm font-medium text-slate-900">{children}</span>
    </div>
  )
}

function couleurAction(action) {
  if (action === 'desactivation') return 'alerte'
  if (action === 'modification') return 'doux'
  return 'succes'
}

/** Phrase lisible expliquant le mode de ciblage des produits. */
function explicationMode(mode) {
  if (mode === 'INCLURE') return 'Cible uniquement les produits listés ci-dessous'
  if (mode === 'EXCLURE') return 'Cible tous les produits SAUF ceux listés ci-dessous'
  return 'Aucun filtre sur les produits'
}

/** Transforme "2026-07-27T09:42:00" en "27/07 09:42". */
function formaterDate(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  const p = (n) => String(n).padStart(2, '0')
  return `${p(d.getDate())}/${p(d.getMonth() + 1)} ${p(d.getHours())}:${p(d.getMinutes())}`
}