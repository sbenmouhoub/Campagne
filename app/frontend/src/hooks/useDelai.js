import { useEffect, useState } from 'react'

/**
 * Retarde la propagation d'une valeur.
 *
 * Sans ce délai, taper « BRUNCH » déclencherait 6 appels à l'API —
 * un par lettre. Ici, l'appel n'est lancé que 300 ms après la
 * dernière frappe.
 */
export function useDelai(valeur, millisecondes = 300) {
  const [valeurRetardee, setValeurRetardee] = useState(valeur)

  useEffect(() => {
    const minuteur = setTimeout(() => setValeurRetardee(valeur), millisecondes)
    // Chaque nouvelle frappe annule le minuteur précédent
    return () => clearTimeout(minuteur)
  }, [valeur, millisecondes])

  return valeurRetardee
}
