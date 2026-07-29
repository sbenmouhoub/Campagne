import { useState } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import {
  obtenirCampagne,
  historiqueCampagne,
  apercuSqlCampagne,
  modifierCampagne,
  testerCampagne,
} from '../api/campagnes'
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

  // Fenêtre d'aperçu SQL : ouverte ou non
  const [apercuOuvert, setApercuOuvert] = useState(false)

  // La requête SQL n'est chargée QUE quand la fenêtre est ouverte
  // (grâce à "enabled") : inutile de la générer si on ne la regarde pas.
  const { data: apercu, isLoading: apercuCharge } = useQuery({
    queryKey: ['apercu-sql', campagneId],
    queryFn: () => apercuSqlCampagne(campagneId),
    enabled: apercuOuvert,
  })

  // Fenêtre de test : ouverte ou non
  const [testOuvert, setTestOuvert] = useState(false)

  // Le test exécute VRAIMENT la requête sur GTS (action à la demande,
  // donc une mutation et pas une query qui se lance toute seule).
  // Le paramètre "tout" : false = aperçu 20, true = tous les contacts.
  const test = useMutation({
    mutationFn: (tout = false) => testerCampagne(campagneId, tout),
  })

  // Ouvre la fenêtre ET lance le test (aperçu par défaut).
  function lancerTest() {
    setTestOuvert(true)
    test.mutate(false)
  }

  const clientRequetes = useQueryClient()

  // Enregistre (ou efface) la requête personnalisée.
  // sql = le texte à enregistrer ; sql = "" => revenir au généré.
  const enregistrementSql = useMutation({
    mutationFn: (sql) => modifierCampagne(campagneId, { sql_personnalise: sql }),
    onSuccess: () => {
      clientRequetes.invalidateQueries({ queryKey: ['apercu-sql', campagneId] })
      clientRequetes.invalidateQueries({
        queryKey: ['campagne-historique', campagneId],
      })
    },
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

        <div className="flex items-center gap-4">
          {/* Bouton aperçu SQL */}
          <button
            type="button"
            onClick={() => setApercuOuvert(true)}
            className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 transition hover:border-marque-300 hover:bg-marque-50 hover:text-marque-700"
          >
            Voir la requête SQL
          </button>

          {/* Bouton test réel : exécute la requête sur GTS (sans envoi Brevo) */}
          <button
            type="button"
            onClick={lancerTest}
            className="rounded-lg bg-marque-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-marque-700"
          >
            Tester la requête
          </button>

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

      {/* Fenêtre de résultats du test */}
      {testOuvert && (
        <ResultatTest
          code={campagne.code}
          enCours={test.isPending}
          erreur={test.error}
          resultat={test.data}
          onRelancer={() => test.mutate(false)}
          onVoirTout={() => test.mutate(true)}
          onFermer={() => setTestOuvert(false)}
        />
      )}

      {/* Fenêtre d'aperçu / édition des requêtes SQL */}
      {apercuOuvert && (
        <ApercuSQL
          code={campagne.code}
          apercu={apercu}
          enCours={apercuCharge}
          onFermer={() => setApercuOuvert(false)}
          onEnregistrer={(sql) => enregistrementSql.mutate(sql)}
          enCoursEnreg={enregistrementSql.isPending}
        />
      )}
    </div>
  )
}

/* ------------------------------------------------------------------ */
/*  Fenêtre de résultats du test (exécution réelle sur GTS)           */
/* ------------------------------------------------------------------ */

function ResultatTest({ code, enCours, erreur, resultat, onRelancer, onVoirTout, onFermer }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="flex max-h-[85vh] w-full max-w-4xl flex-col rounded-xl bg-white shadow-xl">
        {/* En-tête */}
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <div className="flex items-center gap-3">
            <h3 className="text-lg font-semibold text-slate-900">
              Test de la requête — {code}
            </h3>
            {resultat && (
              <Badge variante="succes">{resultat.nb_contacts} contact(s)</Badge>
            )}
          </div>
          <button
            type="button"
            onClick={onFermer}
            className="rounded px-2 py-1 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
          >
            ✕
          </button>
        </div>

        {/* Contenu : 3 cas — chargement, erreur, résultat */}
        <div className="overflow-auto px-6 py-4">
          {enCours ? (
            <p className="py-8 text-center text-sm text-slate-400">
              Extraction en cours sur GTS…
            </p>
          ) : erreur ? (
            // Erreur lisible (ex : 503 « accès GTS non configurés »)
            <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {erreur.message}
            </div>
          ) : resultat ? (
            resultat.nb_contacts === 0 ? (
              <p className="py-8 text-center text-sm text-slate-400">
                Aucun contact ne correspond à cette campagne.
              </p>
            ) : (
              <>
                <table className="w-full border-collapse text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200">
                      {resultat.colonnes.map((c) => (
                        <th
                          key={c}
                          className="whitespace-nowrap px-3 py-2 font-semibold text-slate-600"
                        >
                          {c}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {resultat.lignes.map((ligne, i) => (
                      <tr key={i} className="border-b border-slate-100">
                        {ligne.map((valeur, j) => (
                          <td
                            key={j}
                            className="whitespace-nowrap px-3 py-1.5 text-slate-700"
                          >
                            {valeur}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
                {resultat.tronque && (
                  <div className="mt-3 flex items-center gap-3">
                    <p className="text-xs text-slate-400">
                      Aperçu des 20 premiers contacts sur {resultat.nb_contacts}.
                    </p>
                    <button
                      type="button"
                      onClick={onVoirTout}
                      disabled={enCours}
                      className="text-xs font-medium text-marque-600 transition hover:text-marque-700 hover:underline disabled:opacity-50"
                    >
                      Afficher les {resultat.nb_contacts} contacts
                    </button>
                  </div>
                )}
              </>
            )
          ) : null}
        </div>

        {/* Pied */}
        <div className="flex items-center justify-between border-t border-slate-200 px-6 py-3">
          <p className="text-xs text-slate-400">
            Exécution réelle sur GTS — aucun envoi vers Brevo.
          </p>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={onRelancer}
              disabled={enCours}
              className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 transition hover:border-marque-300 hover:bg-marque-50 hover:text-marque-700 disabled:opacity-50"
            >
              Relancer
            </button>
            <button
              type="button"
              onClick={onFermer}
              className="rounded-lg bg-slate-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-700"
            >
              Fermer
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

/* ------------------------------------------------------------------ */
/*  Fenêtre d'aperçu des requêtes SQL générées                        */
/* ------------------------------------------------------------------ */

function ApercuSQL({ code, apercu, enCours, onFermer, onEnregistrer, enCoursEnreg }) {
  const [mode, setMode] = useState('lecture') // 'lecture' ou 'edition'
  const [texte, setTexte] = useState('') // le SQL en cours d'édition

  const perso = apercu?.sql_personnalise // la requête perso (ou null)

  // Passe en édition : on pré-remplit avec la perso si elle existe,
  // sinon avec la requête générée complète (les 2 parties).
  function commencerEdition() {
    const depart =
      perso ??
      `${apercu?.requete_temp ?? ''}\n\n${apercu?.requete_final ?? ''}`
    setTexte(depart)
    setMode('edition')
  }

  function enregistrer() {
    onEnregistrer(texte) // envoie la perso
    setMode('lecture')
  }

  function revenirAuGenere() {
    onEnregistrer('') // vide = revenir au généré
    setMode('lecture')
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="flex max-h-[85vh] w-full max-w-4xl flex-col rounded-xl bg-white shadow-xl">
        {/* En-tête */}
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <div className="flex items-center gap-3">
            <h3 className="text-lg font-semibold text-slate-900">
              Requête SQL — {code}
            </h3>
            {perso && mode === 'lecture' && (
              <Badge variante="alerte">Personnalisée</Badge>
            )}
          </div>
          <button
            type="button"
            onClick={onFermer}
            className="rounded px-2 py-1 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
          >
            ✕
          </button>
        </div>

        {/* Contenu */}
        <div className="overflow-y-auto px-6 py-4">
          {enCours ? (
            <p className="py-8 text-center text-sm text-slate-400">
              Génération de la requête…
            </p>
          ) : mode === 'edition' ? (
            // --- MODE ÉDITION : une grande zone de texte ---
            <textarea
              value={texte}
              onChange={(e) => setTexte(e.target.value)}
              spellCheck={false}
              className="h-96 w-full rounded-lg bg-slate-900 p-4 font-mono text-xs leading-relaxed text-slate-100 focus:outline-none focus:ring-2 focus:ring-marque-500"
            />
          ) : perso ? (
            // --- LECTURE, version personnalisée ---
            <BlocSQL titre="Requête personnalisée" sql={perso} />
          ) : (
            // --- LECTURE, version générée (2 parties) ---
            <>
              <BlocSQL titre="1. Extraction (crée #TempResult)" sql={apercu?.requete_temp} />
              <BlocSQL titre="2. Résultat final (+ contacts de test)" sql={apercu?.requete_final} />
            </>
          )}
        </div>

        {/* Pied avec les boutons selon le mode */}
        <div className="flex items-center justify-between border-t border-slate-200 px-6 py-3">
          <p className="text-xs text-slate-400">
            {mode === 'edition'
              ? 'Modifie la requête, puis enregistre.'
              : "Aperçu — cette requête n'est pas exécutée."}
          </p>

          <div className="flex gap-2">
            {mode === 'edition' ? (
              <>
                <button
                  type="button"
                  onClick={() => setMode('lecture')}
                  disabled={enCoursEnreg}
                  className="rounded-lg px-4 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-100 disabled:opacity-50"
                >
                  Annuler
                </button>
                <button
                  type="button"
                  onClick={enregistrer}
                  disabled={enCoursEnreg}
                  className="rounded-lg bg-marque-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-marque-700 disabled:opacity-60"
                >
                  {enCoursEnreg ? 'Enregistrement…' : 'Enregistrer'}
                </button>
              </>
            ) : (
              <>
                {perso && (
                  <button
                    type="button"
                    onClick={revenirAuGenere}
                    disabled={enCoursEnreg}
                    className="rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-sm font-medium text-red-700 transition hover:bg-red-100 disabled:opacity-50"
                  >
                    Revenir au généré
                  </button>
                )}
                <button
                  type="button"
                  onClick={commencerEdition}
                  className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 transition hover:border-marque-300 hover:bg-marque-50 hover:text-marque-700"
                >
                  {perso ? 'Modifier' : 'Personnaliser'}
                </button>
                <button
                  type="button"
                  onClick={onFermer}
                  className="rounded-lg bg-slate-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-700"
                >
                  Fermer
                </button>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

/** Un bloc de code SQL avec son titre. */
function BlocSQL({ titre, sql }) {
  return (
    <div className="mb-5">
      <p className="mb-2 text-sm font-medium text-slate-700">{titre}</p>
      <pre className="overflow-x-auto rounded-lg bg-slate-900 p-4 text-xs leading-relaxed text-slate-100">
        {sql}
      </pre>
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