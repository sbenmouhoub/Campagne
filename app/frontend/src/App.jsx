import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'

import { MiseEnPage } from './composants/MiseEnPage'
import { PageCampagnes } from './pages/Campagnes'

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
        </Route>
        <Route path="*" element={<Navigate to="/campagnes" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
