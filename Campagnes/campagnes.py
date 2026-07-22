CAMPAGNES = [
    #visites guidées en francais 
    {
        "nom": "VG_FR",
        "type": "preparation",
        "langue": "FR",
        "produits": [
            2034443959300201327,
            2034543442880200313,
            2034543606870200787,
            2034544122310201261,
            2034544237880201950,
            2034544303540202470,
        ],
        "id_list": 6,
        "on_off": "p",
        "tag": "Campagne_préparation_VG_FR",
        "generic": False,
    },
    #visites guidées en anglais
    {
        "nom": "VG_EN",
        "type": "preparation",
        "langue": "EN",
        "produits": [
            2034443959300201327,
            2034543442880200313,
            2034543606870200787,
            2034544122310201261,
            2034544237880201950,
            2034544303540202470,
        ],
        "id_list": 7,
        "on_off": "p",
        "tag": "Campagne_préparation_VG_EN",
        "generic": False,
    },

    #visites guidées en espagnol
    {
        "nom": "VG_ES",
        "type": "preparation",
        "langue": "ES",
        "produits": [
            2034443959300201327,
            2034543442880200313,
            2034543606870200787,
            2034544122310201261,
            2034544237880201950,
            2034544303540202470,
        ],
        "id_list": 8, # A CONFIRMER !!!
        "on_off": "p",
        "tag": "Campagne_préparation_VG_ES",
        "generic": False,
    },

    # Préparation générique (hors visites guidées et billet parvis)
    {
        "nom": "GENERIQUE",
        "type": "preparation",
        "langue": None,
        "produits": None,     
        "id_list": 13,
        "on_off": "pg",
        "tag": "Campagne_préparation_générique_FR_EN",
        "generic": True,
    },
    # Campagne Brunch
    {
        "nom": "BRUNCH",
        "type": "preparation",
        "langue": None,
        "produits": [
            2331054779690200148
        ],
        "id_list": 18,
        "on_off": "pg",
        "tag": "Campagne_préparation_BRUNCH",
        "generic": True,
    },
    # Campagne Brunch - 2e étage
    {
        "nom": "BRUNCH_2D_ETAGE",
        "type": "preparation",
        "langue": None,
        "produits": [
            2331054882180200392
        ],
        "id_list": 20,
        "on_off": "pg",
        "tag": "Campagne_préparation_BRUNCH_2D_ETAGE",
        "generic": True,
    },
    # Campagne Billet Parvis
    {
        "nom": "BILLET_PARVIS",
        "type": "preparation",
        "langue": None,
        "produits": [
            2416942240410200422
        ],
        "id_list": 22,
        "on_off": "pg",
        "tag": "Campagne_BILLET_PARVIS",
        "generic": True,
    },



    # ======================

    
    #visites guidées en francais 
    {
        "nom": "VG_FR",
        "type": "remerciement",
        "tag": "Campagne_remerciements_VG_FR",
        "langue": "FR",
        "produits": [
            2034443959300201327,
            2034543442880200313,
            2034543606870200787,
            2034544122310201261,
            2034544237880201950,
            2034544303540202470
        ],
        "id_list": 9,
        "generic": False,
        "on_off": "r"
    },

    #visites guidées en anglais
    {
        "nom": "VG_EN",
        "type": "remerciement",
        "tag": "Campagne_remerciements_VG_EN",
        "langue": "EN",
        "produits": [
            2034443959300201327,
            2034543442880200313,
            2034543606870200787,
            2034544122310201261,
            2034544237880201950,
            2034544303540202470
        ],
        "id_list": 10,
        "generic": False,
        "on_off": "r",
    },
    # Campagne Brunch
    {
        "nom": "BRUNCH",
        "type": "remerciement",
        "tag": "Campagne_remerciements_brunch_FR_EN",
        "langue": None,
        "produits": [
            2331054882180200392,
            2331054779690200148
        ],
        "id_list": 19,
        "generic": True,
        "on_off": "rg",
    },
    # Remerciment générique (hors visites guidées et billet parvis)
    {
        "nom": "GENERIQUE",
        "type": "remerciement",
        "tag": "Campagne_remerciements_générique_FR_EN",
        "langue": None,
        "produits": [],
        "id_list": 14,
        "generic": True,
        "on_off": "rg",
    },

]