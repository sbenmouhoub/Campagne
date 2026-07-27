import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'

import { MiseEnPage } from './composants/MiseEnPage'
import { PageCampagnes } from './pages/Campagnes'
import { CampagneDetail } from './pages/CampagneDetail'
import { CampagneModifier } from './pages/CampagneModifier'

/**
 * Routage de l'application.
 *
 * Les routes imbriquées dans <Route element={<MiseEnPage />}>
 * s'affichent à l'intérieur de la mise en page commune, à
 * l'emplacement du <Outlet />.
 *
 * La dernière route attrape toutes les adresses inconnues et
 * renvoie vers /campagnes.
 */
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<MiseEnPage />}>
          <Route path="/campagnes" element={<PageCampagnes />} />
          {/* :id est un paramètre — il change selon la campagne (3, 7...).
              Une seule route sert donc toutes les fiches détail. */}
          <Route path="/campagnes/:id" element={<CampagneDetail />} />
          {/* Page dédiée à la modification d'une campagne. */}
          <Route path="/campagnes/:id/modifier" element={<CampagneModifier />} />
        </Route>
        <Route path="*" element={<Navigate to="/campagnes" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
