"""
sql_builder.py — le constructeur de requêtes SQL adaptatif.

Idée : une requête = un formulaire à trous.
  - parties fixes    -> les constantes ci-dessous
  - trous variables  -> les 7 petites fonctions
  - l'assemblage     -> construire_requetes() (les 2 requêtes finales)
"""

# ---------------------------------------------------------------------
#  Morceaux FIXES (identiques pour toutes les campagnes)
# ---------------------------------------------------------------------

# Filtre B2C : ne garder que les clients particuliers.
ORGANISME_B2C = 1827052865180200042

# Les 7 colonnes extraites de GTS (le SELECT DISTINCT).
COLONNES = """    CONVERT(date, VP.Vp_datedebut) AS Date_visite,
    CONVERT(VARCHAR(5), VP.Vp_dhdebut, 108) AS creneau_horaire,
    CASE
        WHEN SUBSTRING(p.Pr_code,7,2)='FR' THEN 'Français'
        WHEN SUBSTRING(p.Pr_code,7,2)='EN' THEN 'Anglais'
        WHEN SUBSTRING(p.Pr_code,7,2)='ES' THEN 'Espagnol'
    END AS Langue,
    CF.Co_nom AS Nom,
    CF.Co_prenom AS Prenom,
    COR.Co_email AS Email,
    COR.Co_telephonemobile AS Telephone_mobile"""

# Les jointures (toujours les mêmes).
JOINTURES = """FROM Vente V WITH (NOLOCK)
LEFT JOIN VenteProduit VP WITH (NOLOCK)         ON VP.fk_vente = V.Ve_id
LEFT JOIN VenteProduitTicket VPT WITH (NOLOCK)  ON VPT.fk_venteproduit = VP.Vp_id
LEFT JOIN Produit p                             ON p.Pr_id = VP.fk_produit
LEFT JOIN Contact CF WITH (NOLOCK)              ON CF.Co_id = V.fk_contactresponsable
LEFT JOIN ContactToCoordonnee CTC WITH (NOLOCK) ON CTC.fk_contact = V.fk_contact
LEFT JOIN Coordonnee COR WITH (NOLOCK)          ON COR.Co_id = CTC.fk_coordonnee
LEFT JOIN ContactOrganisme CO WITH (NOLOCK)     ON CO.Co_id = CF.fk_contactorganisme"""

# Le bloc « le client est bien venu » (remerciements uniquement).
BLOC_PASSAGE = """  AND EXISTS (
      SELECT 1
      FROM Passage pa WITH (NOLOCK), VenteProduitTicket VPT2 WITH (NOLOCK)
      WHERE pa.fk_venteproduitticket = VPT2.Vp_id
        AND pa.fk_resultatcontroleacces = 0
        AND VPT2.Vp_annule = 0
        AND VPT2.fk_venteproduit = VP.Vp_id
  )"""


# ---------------------------------------------------------------------
#  Les 7 petites fonctions : une par « trou » adaptatif
# ---------------------------------------------------------------------

# Le décalage de date : "+1" pour une prépa, "-2" pour un remerciement.
def _decalage(campagne) -> str:
    d = campagne.decalage_jours
    return f"+{d}" if d >= 0 else str(d)


# Le filtre produit : IN (garder), NOT IN (exclure), ou rien (mode AUCUN).
def _filtre_produits(campagne) -> str:
    if campagne.mode_produits == "AUCUN":
        return ""
    ids = [p.gts_produit_id for p in campagne.produits_effectifs]
    if not ids:
        return ""
    liste = ",".join(str(i) for i in ids)
    operateur = "NOT IN" if campagne.mode_produits == "EXCLURE" else "IN"
    return f"  AND p.fk_produit {operateur} ({liste})"


# Le filtre langue (FR/EN), ou rien si la campagne n'a pas de langue.
def _filtre_langue(campagne) -> str:
    if campagne.langue is None:
        return ""
    return f"  AND SUBSTRING(p.Pr_code,7,2)='{campagne.langue.code}'"


# Le filtre "séance requise" : garder seulement les produits avec un horaire.
def _filtre_seance(campagne) -> str:
    return "  AND VP.fk_seance IS NOT NULL" if campagne.exiger_seance else ""


# Le bloc "passage requis" : vérifie que le client est bien venu (Remerciment).
def _bloc_passage(campagne) -> str:
    return BLOC_PASSAGE if campagne.exiger_passage else ""


# La valeur de langue à mettre dans les lignes des contacts de test.
def _langue_valeur(campagne) -> str:
    if campagne.langue is None:
        return "NULL"
    return f"'{campagne.langue.libelle_gts}'"


# Les contacts de test (Soufiane + Othmane) ajoutés en fin de requête.
def _contacts_test(campagne, contacts) -> str:
    if not contacts:
        return ""
    decalage = _decalage(campagne)
    langue = _langue_valeur(campagne)
    lignes = []
    for c in contacts:
        # téléphone facultatif -> NULL s'il manque
        tel = f"'{c['telephone']}'" if c.get("telephone") else "NULL"
        lignes.append(
            "    UNION ALL\n"
            f"    SELECT CONVERT(date,GETDATE(){decalage}), '09:30', {langue}, "
            f"'{c['nom']}', '{c['prenom']}', '{c['email']}', {tel}"
        )
    return "\n" + "\n".join(lignes)


# ---------------------------------------------------------------------
#  La fonction principale
# ---------------------------------------------------------------------

# Fonction principale : renvoie les 2 requêtes (temp + finale) d'une campagne.
def construire_requetes(campagne, contacts_test=None):
    decalage = _decalage(campagne)

    # On assemble les conditions du WHERE, en ignorant les vides.
    conditions = [
        f"  AND CONVERT(date, VP.Vp_dhdebut) = CONVERT(date, GETDATE(){decalage})",
        _filtre_produits(campagne),
        _filtre_langue(campagne),
        _filtre_seance(campagne),
        _bloc_passage(campagne),
    ]
    # if c : on garde seulement les conditions non vides (on jette les "")
    conditions_sql = "\n".join(c for c in conditions if c)

    # 1re requete : extrait les vrais contacts dans la table temporaire #TempResult
    requete_temp = f"""DROP TABLE IF EXISTS #TempResult;

SELECT DISTINCT
{COLONNES}
INTO #TempResult
{JOINTURES}
WHERE CO.fk_contactorganisme = {ORGANISME_B2C}
  AND VPT.Vp_annule = 0
{conditions_sql}
"""

    # 2e requete : lit #TempResult + colle les contacts de test a la fin
    requete_final = (
        "IF EXISTS (SELECT 1 FROM #TempResult)\n"
        "BEGIN\n"
        "    SELECT * FROM #TempResult"
        f"{_contacts_test(campagne, contacts_test or [])}\n"
        "END"
    )

    return requete_temp, requete_final