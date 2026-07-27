"""
Route des référentiels.

Fournit les « options » des menus déroulants du formulaire :
types de campagne, langues, listes Brevo.
"""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import obtenir_session
from app.models import GroupeProduit, Langue, ListeBrevo, Produit, TypeCampagne
from app.schemas.referentiel import Referentiels

routeur = APIRouter(prefix="/referentiels", tags=["Référentiels"])


@routeur.get(
    "",
    response_model=Referentiels,
    summary="Options des menus déroulants",
    description=(
        "Renvoie en une seule réponse les types, langues et listes Brevo "
        "actifs, pour remplir les menus du formulaire de campagne."
    ),
)
def obtenir_referentiels(
    session: Session = Depends(obtenir_session),
) -> Referentiels:
    # On ne renvoie que les éléments ACTIFS : inutile de proposer dans un
    # menu une langue ou une liste désactivée.
    types = session.scalars(
        select(TypeCampagne)
        .where(TypeCampagne.actif.is_(True))
        .order_by(TypeCampagne.ordre)
    ).all()

    langues = session.scalars(
        select(Langue).where(Langue.actif.is_(True)).order_by(Langue.id)
    ).all()

    listes = session.scalars(
        select(ListeBrevo)
        .where(ListeBrevo.actif.is_(True))
        .order_by(ListeBrevo.list_id_brevo)
    ).all()

    groupes = session.scalars(
        select(GroupeProduit)
        .where(GroupeProduit.actif.is_(True))
        .order_by(GroupeProduit.nom)
    ).all()

    produits = session.scalars(
        select(Produit).where(Produit.actif.is_(True)).order_by(Produit.id)
    ).all()

    return Referentiels(
        types=types,
        langues=langues,
        listes_brevo=listes,
        groupes=groupes,
        produits=produits,
    )