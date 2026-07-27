import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { activerCampagne, listerCampagnes } from '../api/campagnes'
import { useDelai } from '../hooks/useDelai'
import { Badge } from '../composants/Badge'
import { Interrupteur } from '../composants/Interrupteur'
import { Chargement, Erreur, Vide } from '../composants/Etats'

export function PageCampagnes() {
  // useState = la "mémoire" de la page. Chaque ligne donne : la valeur
  // actuelle + une fonction pour la changer. Changer une valeur fait
  // automatiquement redessiner la page par React.
  const [recherche, setRecherche] = useState('')
  const [typeId, setTypeId] = useState('')
  const [etat, setEtat] = useState('')
  const [erreurAction, setErreurAction] = useState(null)
  // Action groupée en attente de confirmation (ou null si aucune)
  const [confirmation, setConfirmation] = useState(null)
  // Portée choisie dans le menu des actions groupées
  const [portee, setPortee] = useState('TOUTES')

  // On retarde la recherche de 300 ms : un seul appel API quand on
  // arrête de taper, au lieu d'un par lettre.
  const rechercheRetardee = useDelai(recherche, 300)

  const filtres = {
    recherche: rechercheRetardee,
    typeId: typeId ? Number(typeId) : undefined,
    actif: etat === '' ? undefined : etat === 'actif',
  }

  // useQuery = LIRE les données depuis l'API, avec cache automatique.
  // Il fournit d'un coup : les données, l'état de chargement et l'erreur.
  // queryKey = l'étiquette du cache. Quand "filtres" change, la requête
  // se relance ; si cette combinaison a déjà été chargée, c'est instantané.
  const { data: campagnes, isLoading, error, refetch, isFetching } = useQuery({
    queryKey: ['campagnes', filtres],
    queryFn: () => listerCampagnes(filtres),
  })

  const clientRequetes = useQueryClient()

  // useMutation = ÉCRIRE (ici : le bouton ON/OFF), avec MISE À JOUR
  // OPTIMISTE en 3 temps :
  //   onMutate  -> on change l'affichage TOUT DE SUITE (sans attendre)
  //   onError   -> si le serveur refuse, on remet l'état d'avant
  //   onSettled -> à la fin, on resynchronise avec le serveur
  const bascule = useMutation({
    mutationFn: ({ id, actif }) => activerCampagne(id, actif),

    onMutate: async ({ id, actif }) => {
      setErreurAction(null)

      // Empêche une requête en cours d'écraser notre modification
      await clientRequetes.cancelQueries({ queryKey: ['campagnes'] })

      // Copie de sauvegarde de toutes les listes en cache
      const sauvegarde = clientRequetes.getQueriesData({ queryKey: ['campagnes'] })

      clientRequetes.setQueriesData({ queryKey: ['campagnes'] }, (ancien) =>
        Array.isArray(ancien)
          ? ancien.map((c) => (c.id === id ? { ...c, actif } : c))
          : ancien,
      )

      return { sauvegarde }
    },

    onError: (err, _variables, contexte) => {
      // Le serveur a refusé : on restaure la copie de sauvegarde
      // (l'interrupteur revient à sa position d'origine) + un message.
      contexte?.sauvegarde?.forEach(([cle, donnees]) =>
        clientRequetes.setQueryData(cle, donnees),
      )
      setErreurAction(err.message)
    },

    onSettled: () => {
      // Succès ou échec : on redemande les données au serveur pour être
      // certain d'afficher la vérité. L'écran ne ment jamais sur la base.
      clientRequetes.invalidateQueries({ queryKey: ['campagnes'] })
    },
  })

  // Bascule GROUPÉE : active/désactive plusieurs campagnes d'un coup.
  // On réutilise la même route que le bouton ON/OFF individuel.
  const basculeGroupee = useMutation({
    mutationFn: async ({ cibles, actif }) => {
      // On ne bascule QUE les campagnes qui doivent réellement changer.
      const aChanger = cibles.filter((c) => c.actif !== actif)
      await Promise.all(aChanger.map((c) => activerCampagne(c.id, actif)))
      return aChanger.length
    },
    onSuccess: () => {
      clientRequetes.invalidateQueries({ queryKey: ['campagnes'] })
      setConfirmation(null)
    },
    onError: (err) => {
      setErreurAction(err.message)
      setConfirmation(null)
    },
  })

  // Prépare une action groupée et ouvre la fenêtre de confirmation.
  // portee : 'PREPARATION' | 'REMERCIEMENT' | 'TOUTES'
  function demanderBascule(portee, actif) {
    setErreurAction(null)
    const cibles = (campagnes ?? []).filter((c) =>
      portee === 'TOUTES' ? true : c.type.code === portee,
    )
    setConfirmation({ portee, actif, cibles })
  }

  const aucunFiltre = !recherche && !typeId && !etat

  return (
    <div className="mx-auto max-w-7xl px-6 py-8">
      <EnTete campagnes={campagnes} enCours={isFetching && !isLoading} />

      <BarreFiltres
        recherche={recherche}
        setRecherche={setRecherche}
        typeId={typeId}
        setTypeId={setTypeId}
        etat={etat}
        setEtat={setEtat}
        onReinitialiser={() => {
          setRecherche('')
          setTypeId('')
          setEtat('')
        }}
        aucunFiltre={aucunFiltre}
      />

      <ActionsGroupees
        campagnes={campagnes}
        portee={portee}
        setPortee={setPortee}
        onBasculer={demanderBascule}
        enCours={basculeGroupee.isPending}
      />

      {erreurAction && (
        <div className="mt-4 flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 p-4">
          <div className="min-w-0 flex-1">
            <p className="text-sm font-medium text-red-900">
              Le changement n&apos;a pas été enregistré
            </p>
            <p className="mt-0.5 text-sm text-red-700">{erreurAction}</p>
          </div>
          <button
            type="button"
            onClick={() => setErreurAction(null)}
            className="shrink-0 rounded px-2 py-1 text-sm text-red-600 transition hover:bg-red-100"
          >
            Fermer
          </button>
        </div>
      )}

      <div className="mt-4 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        {isLoading ? (
          <Chargement lignes={6} />
        ) : error ? (
          <Erreur message={error.message} onReessayer={refetch} />
        ) : campagnes.length === 0 ? (
          <Vide
            titre="Aucune campagne ne correspond"
            detail={
              aucunFiltre
                ? 'La base ne contient aucune campagne.'
                : 'Essaie de modifier ou de réinitialiser les filtres.'
            }
          />
        ) : (
          <Tableau
            campagnes={campagnes}
            onBasculer={(id, actif) => bascule.mutate({ id, actif })}
            idEnCours={bascule.isPending ? bascule.variables?.id : null}
          />
        )}
      </div>

      <p className="mt-4 text-center text-xs text-slate-400">
        Chaque changement est enregistré dans l&apos;historique de la campagne
      </p>

      {/* Fenêtre de confirmation des actions groupées */}
      {confirmation && (
        <DialogueConfirmation
          confirmation={confirmation}
          enCours={basculeGroupee.isPending}
          onAnnuler={() => setConfirmation(null)}
          onConfirmer={() =>
            basculeGroupee.mutate({
              cibles: confirmation.cibles,
              actif: confirmation.actif,
            })
          }
        />
      )}
    </div>
  )
}


/* ------------------------------------------------------------------ */
/*  Barre d'actions groupées : activer/désactiver par groupe          */
/* ------------------------------------------------------------------ */

function ActionsGroupees({ campagnes, portee, setPortee, onBasculer, enCours }) {
  // Les types présents dans les campagnes, sans doublon. Le menu se
  // remplit donc TOUT SEUL : un nouveau type de campagne y apparaît
  // dès qu'au moins une campagne l'utilise, sans toucher au code.
  const typesPresents = [
    ...new Map((campagnes ?? []).map((c) => [c.type.code, c.type])).values(),
  ]

  const styleChamp =
    'rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 ' +
    'focus:border-marque-500 focus:outline-none focus:ring-2 focus:ring-marque-100'

  return (
    <div className="mt-4 ml-auto w-fit rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-slate-500">
        Actions groupées
      </p>
      <div className="flex flex-wrap items-center gap-3">
        {/* Filtre par type — inclut « Toutes » + chaque type existant */}
        <select
          value={portee}
          onChange={(e) => setPortee(e.target.value)}
          className={styleChamp}
        >
          <option value="TOUTES">Toutes les campagnes</option>
          {typesPresents.map((t) => (
            <option key={t.code} value={t.code}>
              {t.libelle}
            </option>
          ))}
        </select>

        <button
          type="button"
          disabled={enCours}
          onClick={() => onBasculer(portee, true)}
          className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-sm font-medium text-emerald-700 transition hover:bg-emerald-100 disabled:opacity-50"
        >
          Activer
        </button>
        <button
          type="button"
          disabled={enCours}
          onClick={() => onBasculer(portee, false)}
          className="rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-sm font-medium text-red-700 transition hover:bg-red-100 disabled:opacity-50"
        >
          Désactiver
        </button>
      </div>
    </div>
  )
}

/* ------------------------------------------------------------------ */
/*  Fenêtre de confirmation d'une action groupée                      */
/* ------------------------------------------------------------------ */

function DialogueConfirmation({ confirmation, enCours, onAnnuler, onConfirmer }) {
  const { actif, cibles } = confirmation
  const verbe = actif ? 'Activer' : 'Désactiver'
  // On compte celles qui vont VRAIMENT changer (les autres sont déjà OK)
  const aChanger = cibles.filter((c) => c.actif !== actif).length

  return (
    // Fond semi-transparent qui couvre l'écran
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 p-4">
      <div className="w-full max-w-md rounded-xl bg-white p-6 shadow-xl">
        <h3 className="text-lg font-semibold text-slate-900">
          {verbe} {cibles.length} campagne{cibles.length > 1 ? 's' : ''} ?
        </h3>
        <p className="mt-2 text-sm text-slate-500">
          {aChanger === 0
            ? 'Aucune campagne à modifier : elles sont déjà dans cet état.'
            : `${aChanger} campagne${aChanger > 1 ? 's' : ''} sera modifiée${aChanger > 1 ? 's' : ''}. Chaque changement est tracé dans l'historique.`}
        </p>

        <div className="mt-6 flex justify-end gap-3">
          <button
            type="button"
            onClick={onAnnuler}
            disabled={enCours}
            className="rounded-lg px-4 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-100 disabled:opacity-50"
          >
            Annuler
          </button>
          <button
            type="button"
            onClick={onConfirmer}
            disabled={enCours || aChanger === 0}
            className={`rounded-lg px-4 py-2 text-sm font-medium text-white transition disabled:opacity-50 ${
              actif ? 'bg-emerald-600 hover:bg-emerald-700' : 'bg-red-600 hover:bg-red-700'
            }`}
          >
            {enCours ? 'En cours…' : 'Confirmer'}
          </button>
        </div>
      </div>
    </div>
  )
}

function EnTete({ campagnes, enCours }) {
  const total = campagnes?.length ?? 0
  const actives = campagnes?.filter((c) => c.actif).length ?? 0
  const preparations = campagnes?.filter((c) => c.type.code === 'PREPARATION').length ?? 0
  const remerciements = campagnes?.filter((c) => c.type.code === 'REMERCIEMENT').length ?? 0

  return (
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Campagnes</h1>
        <p className="mt-1 text-sm text-slate-500">
          Import des contacts GTS vers les listes Brevo
        </p>
      </div>

      <div className="flex gap-6">
        <Compteur valeur={total} libelle="au total" enCours={enCours} />
        <Compteur valeur={actives} libelle="actives" accent={actives > 0} />
        <Compteur valeur={preparations} libelle="préparations" />
        <Compteur valeur={remerciements} libelle="remerciements" />
      </div>
    </div>
  )
}

function Compteur({ valeur, libelle, accent, enCours }) {
  return (
    <div className="text-right">
      <p
        className={`text-2xl font-semibold tabular-nums transition-opacity ${
          accent ? 'text-emerald-600' : 'text-slate-900'
        } ${enCours ? 'opacity-40' : ''}`}
      >
        {valeur}
      </p>
      <p className="text-xs text-slate-500">{libelle}</p>
    </div>
  )
}


function BarreFiltres({
  recherche,
  setRecherche,
  typeId,
  setTypeId,
  etat,
  setEtat,
  onReinitialiser,
  aucunFiltre,
}) {
  const styleChamp =
    'rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 ' +
    'transition focus:border-marque-500 focus:outline-none focus:ring-2 focus:ring-marque-100'

  return (
    <div className="mt-6 flex flex-wrap items-center gap-3">
      <input
        type="search"
        value={recherche}
        onChange={(e) => setRecherche(e.target.value)}
        placeholder="Rechercher un code ou un nom…"
        className={`${styleChamp} min-w-64 flex-1`}
      />

      <select
        value={typeId}
        onChange={(e) => setTypeId(e.target.value)}
        className={styleChamp}
      >
        <option value="">Tous les types</option>
        <option value="1">Préparation</option>
        <option value="2">Remerciement</option>
      </select>

      <select
        value={etat}
        onChange={(e) => setEtat(e.target.value)}
        className={styleChamp}
      >
        <option value="">Tous les états</option>
        <option value="actif">Actives</option>
        <option value="inactif">Inactives</option>
      </select>

      {!aucunFiltre && (
        <button
          type="button"
          onClick={onReinitialiser}
          className="rounded-lg px-3 py-2 text-sm text-slate-500 transition hover:bg-slate-100 hover:text-slate-700"
        >
          Réinitialiser
        </button>
      )}
    </div>
  )
}


function Tableau({ campagnes, onBasculer, idEnCours }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
            <th className="px-4 py-3 font-medium">Campagne</th>
            <th className="px-4 py-3 font-medium">Type</th>
            <th className="px-4 py-3 font-medium">Liste Brevo</th>
            <th className="px-4 py-3 text-center font-medium">État</th>
            <th className="px-4 py-3"></th>{/* colonne des boutons Voir/Modifier */}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {campagnes.map((c) => (
            <Ligne
              key={c.id}
              campagne={c}
              onBasculer={onBasculer}
              enCours={idEnCours === c.id}
            />
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Ligne({ campagne: c, onBasculer, enCours }) {
  return (
    <tr className="transition hover:bg-slate-50">
      {/* Campagne */}
      <td className="px-4 py-3">
        <p className="font-medium text-slate-900">{c.code}</p>
        <p className="text-xs text-slate-500">{c.nom}</p>
      </td>

      {/* Type — la couleur vient de la base */}
      <td className="px-4 py-3">
        <Badge couleur={c.type.couleur}>{c.type.libelle}</Badge>
      </td>

      {/* Liste Brevo */}
      <td className="px-4 py-3">
        <p className="font-medium tabular-nums text-slate-900">
          {c.liste_brevo.list_id_brevo}
        </p>
        <p className="text-xs text-slate-500">{c.liste_brevo.nom}</p>
      </td>

      {/* État */}
      <td className="px-4 py-3">
        <div className="flex flex-col items-center gap-1">
          <Interrupteur
            actif={c.actif}
            desactive={enCours}
            libelle={`Activer ou désactiver ${c.code}`}
            onChange={(nouvelEtat) => onBasculer?.(c.id, nouvelEtat)}
          />
          <span
            className={`text-xs font-medium ${
              c.actif ? 'text-emerald-600' : 'text-slate-400'
            }`}
          >
            {c.actif ? 'ON' : 'OFF'}
          </span>
        </div>
      </td>

      {/* Boutons "Voir" (fiche lecture) et "Modifier" (page dédiée). */}
      <td className="px-4 py-3">
        <div className="flex items-center justify-end gap-2">
          <Link
            to={`/campagnes/${c.id}`}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-600 transition hover:border-marque-300 hover:bg-marque-50 hover:text-marque-700"
          >
            Voir
          </Link>
          <Link
            to={`/campagnes/${c.id}/modifier`}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-600 transition hover:border-marque-300 hover:bg-marque-50 hover:text-marque-700"
          >
            Modifier
          </Link>
        </div>
      </td>
    </tr>
  )
}
