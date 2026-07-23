"""
Routes des campagnes.

Pour l'instant en lecture seule : lister et consulter.
La création, la modification et l'exécution viendront ensuite.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import obtenir_session
from app.models import Campagne, GroupeProduit
from app.schemas import CampagneDetail, CampagneListe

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

    if actif is not None:
        requete = requete.where(Campagne.actif.is_(actif))

    if type_campagne_id is not None:
        requete = requete.where(Campagne.type_campagne_id == type_campagne_id)

    if recherche:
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
    campagne = session.scalars(
        _requete_complete().where(Campagne.id == campagne_id)
    ).first()

    if campagne is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Aucune campagne avec l'identifiant {campagne_id}",
        )

    return campagne
