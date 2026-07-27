"""
Routes des campagnes.

Pour l'instant en lecture seule : lister et consulter.
La création, la modification et l'exécution viendront ensuite.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import obtenir_session
from app.models import Campagne, CampagneHistorique, GroupeProduit
from app.schemas import (
    CampagneActivation,
    CampagneDetail,
    CampagneListe,
    CampagneModification,
    HistoriqueEntree,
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

    # Les champs qu'on autorise à modifier à cette étape (A1).
    # On ne prend QUE ceux réellement envoyés (exclude_unset) : un champ
    # absent = « ne pas toucher », un champ présent = « remplacer ».
    champs_modifiables = ("nom", "description", "tag_bi", "seuil_min_contacts")
    valeurs_envoyees = corps.model_dump(exclude_unset=True)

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
        #    par champ modifié).
        session.add(
            CampagneHistorique(
                campagne_id=campagne.id,
                user_id=None,  # renseigné plus tard, avec l'authentification
                action="modification",
                champ=champ,
                ancienne_valeur=str(ancienne),
                nouvelle_valeur=str(nouvelle),
                motif=corps.motif,
            )
        )
        nb_changements += 1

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
