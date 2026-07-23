import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { activerCampagne, listerCampagnes } from '../api/campagnes'
import { useDelai } from '../hooks/useDelai'
import { Badge } from '../composants/Badge'
import { Interrupteur } from '../composants/Interrupteur'
import { Chargement, Erreur, Vide } from '../composants/Etats'

export function PageCampagnes() {
  // --- Filtres, gardés dans l'état du composant ---
  const [recherche, setRecherche] = useState('')
  const [typeId, setTypeId] = useState('')
  const [etat, setEtat] = useState('')
  const [erreurAction, setErreurAction] = useState(null)

  // La recherche est retardée : un appel API après la frappe,
  // pas un par lettre.
  const rechercheRetardee = useDelai(recherche, 300)

  const filtres = {
    recherche: rechercheRetardee,
    typeId: typeId ? Number(typeId) : undefined,
    actif: etat === '' ? undefined : etat === 'actif',
  }

  /**
   * TanStack Query.
   *
   * queryKey identifie ce jeu de données. Dès qu'une valeur du
   * tableau change, la requête est relancée automatiquement — et
   * si la combinaison a déjà été chargée, le résultat en cache
   * s'affiche instantanément.
   *
   * Sans cette bibliothèque, il faudrait ici trois useState
   * (données, chargement, erreur), un useEffect, et la gestion
   * manuelle des réponses arrivées dans le désordre.
   */
  const { data: campagnes, isLoading, error, refetch, isFetching } = useQuery({
    queryKey: ['campagnes', filtres],
    queryFn: () => listerCampagnes(filtres),
  })

  const clientRequetes = useQueryClient()

  /**
   * Bascule ON/OFF, avec MISE À JOUR OPTIMISTE.
   *
   * Sans elle : clic → attente réseau → l'interrupteur bouge.
   * L'interface paraît lente, on doute d'avoir bien cliqué.
   *
   * Avec elle, trois temps :
   *   onMutate  on modifie l'affichage TOUT DE SUITE, et on garde
   *             une copie de l'état précédent
   *   onError   le serveur a refusé → on remet l'état d'avant et
   *             on affiche le message
   *   onSettled succès ou échec, on redemande les données au
   *             serveur pour être certain d'être synchronisé
   */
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
      contexte?.sauvegarde?.forEach(([cle, donnees]) =>
        clientRequetes.setQueryData(cle, donnees),
      )
      setErreurAction(err.message)
    },

    onSettled: () => {
      clientRequetes.invalidateQueries({ queryKey: ['campagnes'] })
    },
  })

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
    </div>
  )
}

/* ------------------------------------------------------------------ */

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

/* ------------------------------------------------------------------ */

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

/* ------------------------------------------------------------------ */

function Tableau({ campagnes, onBasculer, idEnCours }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
            <th className="px-4 py-3 font-medium">Campagne</th>
            <th className="px-4 py-3 font-medium">Type</th>
            <th className="px-4 py-3 font-medium">Ciblage</th>
            <th className="px-4 py-3 font-medium">Liste Brevo</th>
            <th className="px-4 py-3 text-center font-medium">État</th>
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

      {/* Ciblage */}
      <td className="px-4 py-3">
        <div className="flex flex-wrap items-center gap-1.5">
          <Badge variante="contour">{c.sens_decalage}</Badge>

          <Badge variante={c.mode_produits === 'EXCLURE' ? 'alerte' : 'doux'}>
            {c.mode_produits === 'EXCLURE' ? 'exclut' : 'cible'} {c.nb_produits}{' '}
            produit{c.nb_produits > 1 ? 's' : ''}
          </Badge>

          {c.langue && <Badge variante="contour">{c.langue.code}</Badge>}

          {c.exiger_passage && <Badge variante="doux">passage requis</Badge>}
          {c.exiger_seance && <Badge variante="doux">séance requise</Badge>}
        </div>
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
    </tr>
  )
}
