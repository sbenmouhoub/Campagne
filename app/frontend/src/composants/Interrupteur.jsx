/**
 * Interrupteur ON / OFF.
 *
 * Pour l'instant en LECTURE SEULE : il affiche l'état sans permettre
 * de le changer. L'écriture sera branchée dès que la route
 * PATCH /campagnes/{id}/activer existera côté API.
 *
 * `type="button"` est important : dans un formulaire, un bouton sans
 * type déclenche l'envoi par défaut.
 */
export function Interrupteur({ actif, onChange, desactive = false, libelle }) {
  const lectureSeule = desactive || !onChange

  return (
    <button
      type="button"
      role="switch"
      aria-checked={actif}
      aria-label={libelle}
      disabled={lectureSeule}
      onClick={() => onChange?.(!actif)}
      title={lectureSeule ? 'Modification pas encore disponible' : undefined}
      className={`
        relative inline-flex h-6 w-11 shrink-0 items-center rounded-full
        transition-colors duration-200
        ${actif ? 'bg-emerald-500' : 'bg-slate-300'}
        ${lectureSeule ? 'cursor-default opacity-70' : 'cursor-pointer'}
      `}
    >
      <span
        className={`
          inline-block h-4 w-4 rounded-full bg-white shadow transition-transform duration-200
          ${actif ? 'translate-x-6' : 'translate-x-1'}
        `}
      />
    </button>
  )
}
