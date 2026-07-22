def construire_requete_preparation_temp(campagne):

    # Récupération des paramètres de la campagne
    langue = campagne["langue"]
    produits = ",".join(map(str, campagne["produits"]))

    # Construction du filtre produit selon le type de campagne
    if campagne["generic"] == True:
        # La campagne générique exclut les VG 
        filtre_produit = """
    AND p.fk_produit NOT IN (
        2034443959300201327,
        2034543442880200313,
        2034543606870200787,
        2034544122310201261,
        2034544237880201950,
        2034544303540202470
    )

    AND VP.fk_seance IS NOT NULL
    """

    else:

        produits = ",".join(map(str, campagne["produits"]))

        filtre_produit = f"""
    AND p.fk_produit IN ({produits})
    """

    # Construction du filtre langue
    if langue:
        filtre_langue = f"""
AND SUBSTRING(p.Pr_code,7,2)='{langue}'
"""
    else:
         # Aucun filtre de langue (Brunch, Générique, Billet Parvis...)
        filtre_langue = ""

    requete_temp = f"""
DROP TABLE IF EXISTS #TempResult;

SELECT DISTINCT
    CONVERT(date, VP.Vp_datedebut) AS Date_visite,
    CONVERT(VARCHAR(5), VP.Vp_dhdebut, 108) AS créneau_horaire,

    CASE
        WHEN SUBSTRING(p.Pr_code,7,2)='FR' THEN 'Français'
        WHEN SUBSTRING(p.Pr_code,7,2)='ES' THEN 'Espagnol'
        WHEN SUBSTRING(p.Pr_code,7,2)='EN' THEN 'Anglais'
        
    END AS Langue,

    CF.Co_nom AS Nom,
    CF.Co_prenom AS Prénom,
    COR.Co_email AS Email,
    COR.Co_telephonemobile AS Telephone_mobile

INTO #TempResult

FROM Vente V WITH (NOLOCK)  -- Table des ventes

LEFT JOIN VenteProduit VP WITH (NOLOCK)  -- Produit associé à la vente
    ON VP.fk_vente = V.Ve_id

LEFT JOIN VenteProduitTicket VPT WITH (NOLOCK)  -- Ticket associé au produit
    ON VPT.fk_venteproduit = VP.Vp_id

LEFT JOIN Produit p  -- Informations du produit
    ON p.Pr_id = VP.fk_produit

LEFT JOIN Contact CF WITH (NOLOCK)  -- Responsable de la réservation
    ON CF.Co_id = V.fk_contactresponsable

LEFT JOIN ContactToCoordonnee CTC WITH (NOLOCK)  -- Coordonnées du contact
    ON CTC.fk_contact = V.fk_contact

LEFT JOIN Coordonnee COR WITH (NOLOCK)  -- Email et téléphone du client
    ON COR.Co_id = CTC.fk_coordonnee

LEFT JOIN ContactOrganisme CO WITH (NOLOCK)  -- Organisme auquel appartient le client
    ON CO.Co_id = CF.fk_contactorganisme

WHERE

{filtre_produit}

AND CO.fk_contactorganisme = 1827052865180200042 -- Conserver uniquement les clients B2C

AND CONVERT(date, VP.Vp_dhdebut) = CONVERT(date,GETDATE()+1)

AND VPT.Vp_annule=0

{filtre_langue}


"""

    return requete_temp


#Gestion des visites guidées FR/EN - Gestion des produits(VG   Brunch   Brunch    2e étage    Billet Parvis)


