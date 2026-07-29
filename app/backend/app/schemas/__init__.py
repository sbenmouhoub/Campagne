"""Schémas Pydantic — ce que l'API accepte et renvoie."""

from app.schemas.campagne import (
    ApercuSQL,
    CampagneActivation,
    CampagneDetail,
    CampagneListe,
    CampagneModification,
    GroupeProduitResume,
    HistoriqueEntree,
    LangueResume,
    ListeBrevoResume,
    ProduitResume,
    ResultatTest,
    TypeCampagneResume,
)

__all__ = [
    "LangueResume",
    "ProduitResume",
    "GroupeProduitResume",
    "TypeCampagneResume",
    "ListeBrevoResume",
    "CampagneListe",
    "CampagneDetail",
    "CampagneActivation",
    "CampagneModification",
    "HistoriqueEntree",
    "ApercuSQL",
    "ResultatTest",
]
