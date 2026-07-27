"""
Schémas des référentiels.

Ce sont les « options » qui remplissent les menus déroulants du
formulaire de modification : la liste des types, des langues et des
listes Brevo disponibles.

Purement de la lecture : on expose ce qui existe en base.
"""

from pydantic import BaseModel, ConfigDict, Field


class SchemaBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class TypeOption(SchemaBase):
    id: int
    code: str
    libelle: str
    couleur: str | None = None
    # Utile côté front pour prévisualiser l'effet d'un changement de type
    decalage_jours_defaut: int = Field(
        description="Décalage appliqué par défaut à ce type (+1, -2...)"
    )
    exiger_passage_defaut: bool
    exiger_seance_defaut: bool


class LangueOption(SchemaBase):
    id: int
    code: str
    libelle_affichage: str


class ListeBrevoOption(SchemaBase):
    id: int
    list_id_brevo: int
    nom: str


class GroupeOption(SchemaBase):
    id: int
    nom: str


class ProduitOption(SchemaBase):
    id: int
    libelle: str
    gts_produit_id: int


class Referentiels(SchemaBase):
    """Tout ce dont le formulaire a besoin, en une seule réponse."""

    types: list[TypeOption]
    langues: list[LangueOption]
    listes_brevo: list[ListeBrevoOption]
    groupes: list[GroupeOption]
    produits: list[ProduitOption]