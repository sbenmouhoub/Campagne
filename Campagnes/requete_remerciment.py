def construire_requete_remerciment(campagne):

    # Détermination de la langue affichée dans les contacts de test
    if campagne["langue"] == "FR":
        langue = "'Français'"

    elif campagne["langue"] == "EN":
        langue = "'Anglais'"

    elif campagne["langue"] == "ES":
        langue = "'Espagnol'"

    else:
        # Campagnes Générique
        langue = "NULL"

    if campagne["nom"] == "GENERIQUE":

        requete = """
IF EXISTS (SELECT 1 FROM #TempResult)
BEGIN

    SELECT * FROM #TempResult

    UNION ALL

    SELECT
        CONVERT(date,GETDATE()-2),
        'Benmouhoub',
        'Soufiane',
        'sbenmouhoub@toureiffel.paris',
        '+33753291709'

    UNION ALL

    SELECT
        CONVERT(date,GETDATE()-2),
        'Ouadghiri',
        'Othmane',
        'oouadghiri@toureiffel.paris',
        '+33655986532'

END

ELSE
BEGIN

    SELECT
        NULL AS Date_visite,
        NULL AS Nom,
        NULL AS Prénom,
        NULL AS Email,
        NULL AS Telephone_mobile

END
"""

    # Campagnes VG
    else:

        requete = f"""
IF EXISTS (SELECT 1 FROM #TempResult)
BEGIN

    SELECT * FROM #TempResult

    UNION ALL

    SELECT
        CONVERT(date,GETDATE()-2),
        '09:30',
        {langue},
        'Benmouhoub',
        'Soufiane',
        'sbenmouhoub@toureiffel.paris',
        '+33753291709'

    UNION ALL

    SELECT
        CONVERT(date,GETDATE()-2),
        '09:30',
        {langue},
        'Ouadghiri',
        'Othmane',
        'oouadghiri@toureiffel.paris',
        '+33655986532'

END

ELSE
BEGIN

    SELECT
        NULL AS Date_visite,
        NULL AS créneau_horaire,
        NULL AS Langue,
        NULL AS Nom,
        NULL AS Prénom,
        NULL AS Email,
        NULL AS Telephone_mobile

END
"""

    return requete