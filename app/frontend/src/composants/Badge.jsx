/**
 * Pastille colorée : type de campagne, langue, mode de ciblage.
 *
 * La couleur du type vient de la BASE DE DONNÉES
 * (types_campagne.couleur). Créer un nouveau type depuis
 * l'interface lui donnera sa couleur automatiquement, sans
 * toucher à ce fichier.
 */
export function Badge({ children, couleur, variante = 'doux' }) {
  if (couleur) {
    // Couleur libre venant de la base : on l'applique en style inline
    return (
      <span
        className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium"
        style={{
          backgroundColor: `${couleur}15`, // 15 en hexa ≈ 8 % d'opacité
          color: couleur,
        }}
      >
        <span
          className="h-1.5 w-1.5 rounded-full"
          style={{ backgroundColor: couleur }}
        />
        {children}
      </span>
    )
  }

  const variantes = {
    doux: 'bg-slate-100 text-slate-700',
    contour: 'border border-slate-200 bg-white text-slate-600',
    succes: 'bg-emerald-50 text-emerald-700',
    alerte: 'bg-amber-50 text-amber-700',
  }

  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium ${variantes[variante]}`}
    >
      {children}
    </span>
  )
}
