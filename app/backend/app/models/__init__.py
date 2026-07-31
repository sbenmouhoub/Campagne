"""
Modèles SQLAlchemy — la structure des tables décrite en Python.

L'import de tous les modèles ici permet à SQLAlchemy de résoudre les
relations entre eux, quel que soit l'ordre d'import ailleurs dans
l'application.
"""

from app.models.brevo import CompteBrevo, ListeBrevo
from app.models.campagne import Campagne, TypeCampagne, campagne_produits
from app.models.execution import Execution
from app.models.historique import CampagneHistorique
from app.models.referentiel import (
    GroupeProduit,
    Langue,
    Produit,
    groupe_produit_items,
)

__all__ = [
    "Langue",
    "Produit",
    "GroupeProduit",
    "groupe_produit_items",
    "CompteBrevo",
    "ListeBrevo",
    "TypeCampagne",
    "Campagne",
    "campagne_produits",
    "CampagneHistorique",
    "Execution",
]
