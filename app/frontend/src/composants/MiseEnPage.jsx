import { NavLink, Outlet } from 'react-router-dom'

/**
 * Cadre commun à toutes les pages : barre de navigation en haut,
 * contenu en dessous.
 *
 * <Outlet /> est l'emplacement où React Router insère la page
 * correspondant à l'adresse courante. Écrire la navigation ici
 * évite de la répéter dans chaque page.
 */
export function MiseEnPage() {
  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center gap-8 px-6">
          <span className="py-4 font-semibold text-slate-900">
            Campagnes Brevo
          </span>

          <nav className="flex gap-1">
            <Onglet vers="/campagnes">Campagnes</Onglet>
          </nav>
        </div>
      </header>

      <main>
        <Outlet />
      </main>
    </div>
  )
}

/** Onglet de navigation, souligné quand il est actif. */
function Onglet({ vers, children }) {
  return (
    <NavLink
      to={vers}
      className={({ isActive }) =>
        `border-b-2 px-3 py-4 text-sm font-medium transition ${
          isActive
            ? 'border-marque-600 text-marque-700'
            : 'border-transparent text-slate-500 hover:text-slate-800'
        }`
      }
    >
      {children}
    </NavLink>
  )
}
