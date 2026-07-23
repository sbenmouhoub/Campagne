/**
 * Les trois états d'une page qui charge des données.
 *
 * Les regrouper ici évite de réécrire le même bloc « chargement /
 * erreur / vide » dans chaque page.
 */

/** Squelette animé pendant le chargement.
 *
 *  Préféré à un simple « Chargement… » : la page garde sa forme,
 *  donc rien ne saute quand les données arrivent.
 */
export function Chargement({ lignes = 5 }) {
  return (
    <div className="space-y-2 p-4">
      {Array.from({ length: lignes }).map((_, i) => (
        <div
          key={i}
          className="h-14 animate-pulse rounded-lg bg-slate-100"
          style={{ animationDelay: `${i * 80}ms` }}
        />
      ))}
    </div>
  )
}

/** Message d'erreur, avec possibilité de réessayer. */
export function Erreur({ message, onReessayer }) {
  return (
    <div className="m-4 rounded-lg border border-red-200 bg-red-50 p-6 text-center">
      <p className="font-medium text-red-900">Impossible de charger les données</p>
      <p className="mt-1 text-sm text-red-700">{message}</p>
      {onReessayer && (
        <button
          type="button"
          onClick={onReessayer}
          className="mt-4 rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-red-700"
        >
          Réessayer
        </button>
      )}
    </div>
  )
}

/** Aucun résultat. */
export function Vide({ titre, detail }) {
  return (
    <div className="p-12 text-center">
      <p className="font-medium text-slate-700">{titre}</p>
      {detail && <p className="mt-1 text-sm text-slate-500">{detail}</p>}
    </div>
  )
}
