"""
Référentiels : langues, produits, groupes de produits.

Chaque classe correspond à une table. Chaque attribut correspond
à une colonne. SQLAlchemy traduit les accès Python en SQL.
"""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    String,
    Table,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


# Table de LIAISON entre les groupes et les produits.
# Elle ne porte aucune logique propre (juste "tel produit est dans tel
# groupe"), on la déclare donc comme simple Table et non comme classe.
# La clé primaire porte sur les DEUX colonnes : un produit ne peut pas
# être ajouté deux fois au même groupe.
groupe_produit_items = Table(
    "groupe_produit_items",
    Base.metadata,
    Column("groupe_produit_id", ForeignKey("groupes_produits.id"), primary_key=True),
    Column("produit_id", ForeignKey("produits.id"), primary_key=True),
    Column("created_at", DateTime, server_default=func.now()),
)


class Langue(Base):
    """Langues des produits.

    Remplace le bloc CASE écrit en dur dans les fichiers de requêtes :
        WHEN SUBSTRING(p.Pr_code,7,2)='FR' THEN 'Français'
    """

    __tablename__ = "langues"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(2))
    libelle_gts: Mapped[str] = mapped_column(String(30))
    libelle_affichage: Mapped[str] = mapped_column(String(50))
    actif: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    def __repr__(self) -> str:
        return f"<Langue {self.code}>"


class Produit(Base):
    """Catalogue des produits GTS.

    `gts_produit_id` correspond à Produit.fk_produit dans GTS —
    l'identifiant du produit PARENT, dont chaque langue est une
    déclinaison. C'est pourquoi les mêmes 6 identifiants servent
    aux campagnes FR, EN et ES.
    """

    __tablename__ = "produits"

    id: Mapped[int] = mapped_column(primary_key=True)
    # BigInteger (et pas Integer) car les identifiants GTS font 19 chiffres :
    # un entier classique déborderait et tronquerait la valeur.
    gts_produit_id: Mapped[int] = mapped_column(BigInteger)
    libelle: Mapped[str] = mapped_column(String(150))
    code_produit: Mapped[str | None] = mapped_column(String(30))
    description: Mapped[str | None] = mapped_column(String(255))
    actif: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Groupes auxquels ce produit appartient
    groupes: Mapped[list["GroupeProduit"]] = relationship(
        secondary=groupe_produit_items,
        back_populates="produits",
    )

    def __repr__(self) -> str:
        return f"<Produit {self.libelle}>"


class GroupeProduit(Base):
    """Ensemble de produits réutilisable.

    « Visites guidées » remplace les 6 identifiants qui étaient
    recopiés dans les 4 fichiers de requêtes. Ajouter une visite
    guidée devient une modification unique.
    """

    __tablename__ = "groupes_produits"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(String(255))
    actif: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Produits contenus dans ce groupe
    produits: Mapped[list[Produit]] = relationship(
        secondary=groupe_produit_items,
        back_populates="groupes",
        order_by=Produit.id,
    )

    def __repr__(self) -> str:
        return f"<GroupeProduit {self.nom} ({len(self.produits)} produits)>"
