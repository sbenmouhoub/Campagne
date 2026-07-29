"""
Routes des campagnes.

Pour l'instant en lecture seule : lister et consulter.
La création, la modification et l'exécution viendront ensuite.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, text
from sqlalchemy.orm import Session, selectinload

from app.core.database import obtenir_session
from app.models import (
    Campagne,
    CampagneHistorique,
    GroupeProduit,
    Langue,
    ListeBrevo,
    Produit,
    TypeCampagne,
)
from app.moteur.connexions import ConnexionGtsError, connexion_gts
from app.moteur.sql_builder import construire_requetes
from app.schemas import (
    ApercuSQL,
    CampagneActivation,
    CampagneDetail,
    CampagneListe,
    CampagneModification,
    HistoriqueEntree,
    ResultatTest,
)

routeur = APIRouter(prefix="/campagnes", tags=["Campagnes"])


def _requete_complete():
    """Requête de base, avec le chargement anticipé des relations.

    `selectinload` évite le problème classique dit « N+1 » : sans lui,
    afficher 10 campagnes déclencherait 1 requête pour la liste, puis
    10 requêtes pour les types, 10 pour les listes Brevo, 10 pour les
    langues... soit une cinquantaine d'allers-retours au lieu de six.
    """
    return (
        select(Campagne)
        .where(Campagne.supprime.is_(False))
        .options(
            selectinload(Campagne.type),
            selectinload(Campagne.liste_brevo),
            selectinload(Campagne.langue),
            selectinload(Campagne.groupe_produit).selectinload(GroupeProduit.produits),
            selectinload(Campagne.produits),
        )
    )


@routeur.get(
    "",
    response_model=list[CampagneListe],
    summary="Lister les campagnes",
    description="Renvoie les campagnes non supprimées, avec des filtres facultatifs.",
)
def lister_campagnes(
    session: Session = Depends(obtenir_session),
    actif: bool | None = Query(
        None, description="Filtrer sur l'état ON/OFF"
    ),
    type_campagne_id: int | None = Query(
        None, description="1 = préparation, 2 = remerciement"
    ),
    recherche: str | None = Query(
        None, min_length=2, description="Recherche dans le code et le nom"
    ),
) -> list[Campagne]:
    requete = _requete_complete()

    # On ajoute chaque filtre SEULEMENT s'il est fourni dans l'URL.
    if actif is not None:
        requete = requete.where(Campagne.actif.is_(actif))

    if type_campagne_id is not None:
        requete = requete.where(Campagne.type_campagne_id == type_campagne_id)

    if recherche:
        # %...% = "contient" en SQL. Cherche dans le code OU le nom.
        motif = f"%{recherche}%"
        requete = requete.where(
            Campagne.code.like(motif) | Campagne.nom.like(motif)
        )

    requete = requete.order_by(
        Campagne.type_campagne_id,
        Campagne.ordre_execution,
        Campagne.code,
    )

    return list(session.scalars(requete).all())


@routeur.get(
    "/{campagne_id}",
    response_model=CampagneDetail,
    summary="Consulter une campagne",
    responses={404: {"description": "Campagne introuvable"}},
)
def obtenir_campagne(
    campagne_id: int,
    session: Session = Depends(obtenir_session),
) -> Campagne:
    return _charger_ou_404(session, campagne_id)


@routeur.put(
    "/{campagne_id}",
    response_model=CampagneDetail,
    summary="Modifier les champs simples d'une campagne",
    description=(
        "Modifie nom, description, tag BI et seuil minimum. "
        "Seuls les champs envoyés sont changés. Chaque champ modifié "
        "est tracé dans l'historique (une ligne par champ)."
    ),
    responses={404: {"description": "Campagne introuvable"}},
)
def modifier_campagne(
    campagne_id: int,
    corps: CampagneModification,
    session: Session = Depends(obtenir_session),
) -> Campagne:
    campagne = _charger_ou_404(session, campagne_id)

    # Les champs qu'on autorise à modifier (A1 + les 2 menus de A2-a).
    # On ne prend QUE ceux réellement envoyés (exclude_unset) : un champ
    # absent = « ne pas toucher », un champ présent = « remplacer ».
    champs_modifiables = (
        "nom", "description", "tag_bi", "seuil_min_contacts",
        "langue_id", "brevo_liste_id",
        "type_campagne_id", "decalage_jours", "exiger_passage", "exiger_seance",
        "mode_produits", "groupe_produit_id",
        "sql_personnalise",
    )
    valeurs_envoyees = corps.model_dump(exclude_unset=True)

    # Mode expert : une requête vide signifie « revenir au généré »,
    # on stocke donc NULL plutôt qu'une chaîne vide.
    if valeurs_envoyees.get("sql_personnalise") is not None:
        if valeurs_envoyees["sql_personnalise"].strip() == "":
            valeurs_envoyees["sql_personnalise"] = None

    # Validation des clés étrangères : une valeur qui ne pointe vers rien
    # est refusée AVANT toute modification, avec un message clair.
    if valeurs_envoyees.get("langue_id") is not None:
        existe = session.get(Langue, valeurs_envoyees["langue_id"])
        if existe is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Langue {valeurs_envoyees['langue_id']} introuvable",
            )

    if valeurs_envoyees.get("brevo_liste_id") is not None:
        existe = session.get(ListeBrevo, valeurs_envoyees["brevo_liste_id"])
        if existe is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Liste Brevo {valeurs_envoyees['brevo_liste_id']} introuvable",
            )

    if valeurs_envoyees.get("type_campagne_id") is not None:
        existe = session.get(TypeCampagne, valeurs_envoyees["type_campagne_id"])
        if existe is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Type {valeurs_envoyees['type_campagne_id']} introuvable",
            )

    if valeurs_envoyees.get("groupe_produit_id") is not None:
        existe = session.get(GroupeProduit, valeurs_envoyees["groupe_produit_id"])
        if existe is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Groupe {valeurs_envoyees['groupe_produit_id']} introuvable",
            )

    # produits_ids : chaque produit de la liste doit exister
    produits_demandes = None
    if "produits_ids" in valeurs_envoyees and valeurs_envoyees["produits_ids"] is not None:
        produits_demandes = []
        for pid in valeurs_envoyees["produits_ids"]:
            produit = session.get(Produit, pid)
            if produit is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Produit {pid} introuvable",
                )
            produits_demandes.append(produit)

    nb_changements = 0
    for champ in champs_modifiables:
        if champ not in valeurs_envoyees:
            continue  # champ non envoyé -> on n'y touche pas

        ancienne = getattr(campagne, champ)
        nouvelle = valeurs_envoyees[champ]

        if ancienne == nouvelle:
            continue  # valeur identique -> rien à changer, pas de trace

        # 1) on applique la nouvelle valeur
        setattr(campagne, champ, nouvelle)

        # 2) on trace CE champ dans l'historique (option A : une ligne
        #    par champ modifié). On enregistre des libellés LISIBLES
        #    (« langue : Français → Anglais »), pas les identifiants bruts.
        session.add(
            CampagneHistorique(
                campagne_id=campagne.id,
                user_id=None,  # renseigné plus tard, avec l'authentification
                action="modification",
                champ=LIBELLES_CHAMPS.get(champ, champ),
                ancienne_valeur=_valeur_lisible(session, champ, ancienne),
                nouvelle_valeur=_valeur_lisible(session, champ, nouvelle),
                motif=corps.motif,
            )
        )
        nb_changements += 1

    # --- Produits ciblés individuellement ---
    # C'est une RELATION (plusieurs produits), pas une simple colonne :
    # on la traite à part. Historique détaillé (option B) : une ligne
    # par produit ajouté ou retiré.
    if produits_demandes is not None:
        anciens = {p.id: p for p in campagne.produits}
        nouveaux = {p.id: p for p in produits_demandes}

        ajoutes = [p for pid, p in nouveaux.items() if pid not in anciens]
        retires = [p for pid, p in anciens.items() if pid not in nouveaux]

        for p in ajoutes:
            session.add(
                CampagneHistorique(
                    campagne_id=campagne.id, user_id=None,
                    action="modification", champ="produit ajouté",
                    ancienne_valeur=None, nouvelle_valeur=p.libelle,
                    motif=corps.motif,
                )
            )
            nb_changements += 1
        for p in retires:
            session.add(
                CampagneHistorique(
                    campagne_id=campagne.id, user_id=None,
                    action="modification", champ="produit retiré",
                    ancienne_valeur=p.libelle, nouvelle_valeur=None,
                    motif=corps.motif,
                )
            )
            nb_changements += 1

        # On remplace la liste seulement s'il y a un vrai changement
        if ajoutes or retires:
            campagne.produits = produits_demandes

    # Si rien n'a changé, inutile d'écrire quoi que ce soit :
    # on renvoie simplement la campagne telle quelle.
    if nb_changements > 0:
        session.flush()
        session.refresh(campagne)

    return campagne


@routeur.patch(
    "/{campagne_id}/activer",
    response_model=CampagneDetail,
    summary="Activer ou désactiver une campagne",
    description=(
        "Bascule le ON/OFF. Chaque changement est enregistré dans "
        "l'historique avec sa date et son motif éventuel."
    ),
    responses={404: {"description": "Campagne introuvable"}},
)
def activer_campagne(
    campagne_id: int,
    corps: CampagneActivation,
    session: Session = Depends(obtenir_session),
) -> Campagne:
    campagne = _charger_ou_404(session, campagne_id)

    ancien_etat = campagne.actif

    # Si l'état demandé est déjà celui en place, on ne fait RIEN.
    # Ça évite de polluer l'historique avec des lignes inutiles
    # (double clic, requête rejouée, deux onglets ouverts...).
    if ancien_etat == corps.actif:
        return campagne

    # 1) on change l'état de la campagne
    campagne.actif = corps.actif

    # 2) on trace le changement dans l'historique.
    # Ces deux actions partent dans la MÊME session : soit les deux
    # sont enregistrées ensemble (commit), soit aucune (rollback).
    # Jamais "activée mais sans trace".
    session.add(
        CampagneHistorique(
            campagne_id=campagne.id,
            user_id=None,  # sera renseigné quand l'authentification existera
            action="activation" if corps.actif else "desactivation",
            champ="actif",
            ancienne_valeur=str(ancien_etat),
            nouvelle_valeur=str(corps.actif),
            motif=corps.motif,
        )
    )

    # flush = envoie les modifs à MySQL sans valider, pour que la
    # réponse renvoyée soit bien à jour. Le commit final est fait par
    # obtenir_session à la fin de la requête.
    session.flush()
    session.refresh(campagne)

    return campagne


@routeur.get(
    "/{campagne_id}/historique",
    response_model=list[HistoriqueEntree],
    summary="Historique d'une campagne",
    description="Les changements les plus récents en premier.",
)
def historique_campagne(
    campagne_id: int,
    session: Session = Depends(obtenir_session),
    limite: int = Query(50, ge=1, le=500),
) -> list[CampagneHistorique]:
    _charger_ou_404(session, campagne_id)

    return list(
        session.scalars(
            select(CampagneHistorique)
            .where(CampagneHistorique.campagne_id == campagne_id)
            .order_by(CampagneHistorique.horodatage.desc(), CampagneHistorique.id.desc())
            .limit(limite)
        ).all()
    )


# Libellés lisibles des champs, pour l'historique (au lieu de "langue_id").
LIBELLES_CHAMPS = {
    "nom": "nom",
    "description": "description",
    "tag_bi": "tag BI",
    "seuil_min_contacts": "seuil minimum",
    "langue_id": "langue",
    "brevo_liste_id": "liste Brevo",
    "type_campagne_id": "type",
    "decalage_jours": "décalage (jours)",
    "exiger_passage": "passage requis",
    "exiger_seance": "séance requise",
    "mode_produits": "mode produits",
    "groupe_produit_id": "groupe de produits",
    "sql_personnalise": "requête SQL",
}


def _valeur_lisible(session: Session, champ: str, valeur) -> str:
    """Traduit une valeur brute en texte lisible pour l'historique.

    Pour les clés étrangères, on remonte le libellé plutôt que l'id :
      langue_id = 1  ->  "Français"
      langue_id = None -> "Toutes les langues"
    """
    # La requête SQL peut être un gros texte : on ne garde qu'une trace
    # courte dans l'historique, pas le SQL complet.
    if champ == "sql_personnalise":
        return "Requête personnalisée" if valeur else "Requête générée"

    if valeur is None:
        return "Toutes les langues" if champ == "langue_id" else "—"

    if champ == "langue_id":
        langue = session.get(Langue, valeur)
        return langue.libelle_affichage if langue else str(valeur)

    if champ == "brevo_liste_id":
        liste = session.get(ListeBrevo, valeur)
        return f"{liste.list_id_brevo} — {liste.nom}" if liste else str(valeur)

    if champ == "type_campagne_id":
        type_c = session.get(TypeCampagne, valeur)
        return type_c.libelle if type_c else str(valeur)

    if champ == "groupe_produit_id":
        groupe = session.get(GroupeProduit, valeur)
        return groupe.nom if groupe else str(valeur)

    # Booléens : Oui / Non plutôt que True / False
    if isinstance(valeur, bool):
        return "Oui" if valeur else "Non"

    return str(valeur)


@routeur.get(
    "/{campagne_id}/apercu-sql",
    response_model=ApercuSQL,
    summary="Aperçu des requêtes SQL générées",
    description=(
        "Génère et renvoie les 2 requêtes SQL de la campagne, SANS les "
        "exécuter. Purement informatif : aucun accès à GTS ni Brevo."
    ),
    responses={404: {"description": "Campagne introuvable"}},
)
def apercu_sql(
    campagne_id: int,
    session: Session = Depends(obtenir_session),
) -> ApercuSQL:
    campagne = _charger_ou_404(session, campagne_id)

    # Les contacts de test rattachés à cette campagne (s'ils sont actifs).
    contacts = session.execute(
        text(
            "SELECT ct.nom, ct.prenom, ct.email, ct.telephone "
            "FROM campagne_contacts_test cct "
            "JOIN contacts_test ct ON ct.id = cct.contact_test_id "
            "WHERE cct.campagne_id = :cid AND ct.actif = 1"
        ),
        {"cid": campagne_id},
    )
    contacts_test = [dict(row._mapping) for row in contacts]

    # On appelle le constructeur de requêtes (le sql_builder).
    requete_temp, requete_final = construire_requetes(campagne, contacts_test)

    return ApercuSQL(
        requete_temp=requete_temp,
        requete_final=requete_final,
        sql_personnalise=campagne.sql_personnalise,
    )


@routeur.post(
    "/{campagne_id}/tester",
    response_model=ResultatTest,
    summary="Tester une campagne (exécute la requête sur GTS)",
    description=(
        "Exécute la requête de la campagne sur GTS et renvoie les contacts "
        "extraits (aperçu). AUCUN envoi vers Brevo : c'est juste pour voir "
        "qui la requête remonte. Nécessite l'accès au réseau interne / VPN."
    ),
    responses={
        404: {"description": "Campagne introuvable"},
        503: {"description": "GTS injoignable ou non configuré"},
    },
)
def tester_campagne(
    campagne_id: int,
    tout: bool = Query(
        default=False,
        description="False = aperçu de 20 contacts ; True = tous les contacts",
    ),
    session: Session = Depends(obtenir_session),
) -> ResultatTest:
    campagne = _charger_ou_404(session, campagne_id)

    # 1. Les contacts de test de la campagne (toi + Othmane)
    contacts = session.execute(
        text(
            "SELECT ct.nom, ct.prenom, ct.email, ct.telephone "
            "FROM campagne_contacts_test cct "
            "JOIN contacts_test ct ON ct.id = cct.contact_test_id "
            "WHERE cct.campagne_id = :cid AND ct.actif = 1"
        ),
        {"cid": campagne_id},
    )
    contacts_test = [dict(row._mapping) for row in contacts]

    # 2. On construit les 2 requêtes (sql_builder)
    requete_temp, requete_final = construire_requetes(campagne, contacts_test)

    # 3. On se connecte à GTS et on exécute (lecture seule, aucun envoi)
    try:
        conn = connexion_gts()
    except ConnexionGtsError as err:
        # 503 = service indisponible (GTS injoignable / non configuré)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(err),
        ) from err

    try:
        cur = conn.cursor()
        cur.execute(requete_temp)   # crée #TempResult (aucune ligne renvoyée)
        cur.execute(requete_final)  # renvoie les contacts

        # Si #TempResult est vide, il peut n'y avoir aucun résultat.
        try:
            toutes_lignes = cur.fetchall()
            colonnes = [c[0] for c in cur.description]
        except Exception:
            toutes_lignes = []
            colonnes = []
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Erreur pendant l'exécution de la requête : {str(err)[:200]}",
        ) from err
    finally:
        conn.close()

    # 4. On prépare les lignes, tout converti en texte.
    #    Par défaut : aperçu de 20 lignes. Si tout=True : la totalité.
    LIMITE = 20
    lignes_a_montrer = toutes_lignes if tout else toutes_lignes[:LIMITE]
    apercu = [
        [("" if v is None else str(v)) for v in ligne]
        for ligne in lignes_a_montrer
    ]

    return ResultatTest(
        nb_contacts=len(toutes_lignes),
        colonnes=colonnes,
        lignes=apercu,
        # tronque = True seulement si on a coupé (donc jamais quand tout=True)
        tronque=not tout and len(toutes_lignes) > LIMITE,
    )


def _charger_ou_404(session: Session, campagne_id: int) -> Campagne:
    """Charge une campagne, ou renvoie une erreur 404 explicite."""
    campagne = session.scalars(
        _requete_complete().where(Campagne.id == campagne_id)
    ).first()

    if campagne is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Aucune campagne avec l'identifiant {campagne_id}",
        )

    return campagne
