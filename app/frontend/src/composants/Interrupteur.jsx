/**
 * Interrupteur ON / OFF.
 *
 * Sans `onChange`, il reste en lecture seule : le composant s'adapte
 * à ce qu'on lui donne, il n'a pas besoin de savoir si l'écriture est
 * disponible ou non.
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
      title={
        desactive
          ? 'Enregistrement en cours…'
          : lectureSeule
            ? 'Lecture seule'
            : actif
              ? 'Désactiver cette campagne'
              : 'Activer cette campagne'
      }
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
