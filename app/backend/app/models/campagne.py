"""
Campagnes et types de campagne.

Ces deux classes remplacent à elles seules campagnes.py et les
4 fichiers requete_*.py :

  TypeCampagne  porte ce qui distingue une préparation d'un
                remerciement (décalage de date, contrôle de passage)

  Campagne      porte tout le reste : ciblage, liste Brevo, format,
                planification, état ON/OFF
"""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Table,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.brevo import ListeBrevo
from app.models.referentiel import GroupeProduit, Langue, Produit


# Table de LIAISON campagne <-> produits.
# Elle stocke les produits ciblés INDIVIDUELLEMENT par une campagne,
# en plus (ou à la place) de son groupe.
#   - en mode INCLURE : produits visés en plus du groupe
#   - en mode EXCLURE : produits exclus en plus du groupe
# (C'est ici que vivent les brunchs exclus des campagnes génériques.)
campagne_produits = Table(
    "campagne_produits",
    Base.metadata,
    Column("campagne_id", ForeignKey("campagnes.id"), primary_key=True),
    Column("produit_id", ForeignKey("produits.id"), primary_key=True),
    Column("created_at", DateTime, server_default=func.now()),
)


class TypeCampagne(Base):
    """Préréglage réutilisable.

    Toute la différence entre « Préparation » et « Remerciement »
    tient dans deux colonnes :

        Préparation   decalage_jours_defaut = +1,  passage non requis
        Remerciement  decalage_jours_defaut = -2,  passage requis

    Ajouter un type « Relance J+7 » = une ligne insérée. Aucun code.
    """

    __tablename__ = "types_campagne"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40))
    libelle: Mapped[str] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(String(255))

    decalage_jours_defaut: Mapped[int] = mapped_column(SmallInteger, default=1)
    exiger_passage_defaut: Mapped[bool] = mapped_column(Boolean, default=False)
    exiger_seance_defaut: Mapped[bool] = mapped_column(Boolean, default=False)
    format_import_defaut_id: Mapped[int | None] = mapped_column(Integer)
    template_sql_defaut_id: Mapped[int | None] = mapped_column(Integer)

    couleur: Mapped[str | None] = mapped_column(String(7))
    ordre: Mapped[int] = mapped_column(Integer, default=100)
    systeme: Mapped[bool] = mapped_column(Boolean, default=False)
    actif: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    campagnes: Mapped[list["Campagne"]] = relationship(back_populates="type")

    def __repr__(self) -> str:
        return f"<TypeCampagne {self.code}>"


class Campagne(Base):
    """Une campagne emailing.

    Les 5 colonnes de ciblage (decalage_jours, mode_produits,
    groupe_produit_id, exiger_passage, exiger_seance) sont
    l'intégralité de ce qui variait entre les 4 fichiers de
    requêtes. Tout le reste du SQL était identique.
    """

    __tablename__ = "campagnes"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(60))
    nom: Mapped[str] = mapped_column(String(120))
    description: Mapped[str | None] = mapped_column(Text)

    # --- Liens vers d'autres tables (ForeignKey = clé étrangère) ---
    type_campagne_id: Mapped[int] = mapped_column(ForeignKey("types_campagne.id"))
    brevo_liste_id: Mapped[int] = mapped_column(ForeignKey("brevo_listes.id"))
    langue_id: Mapped[int | None] = mapped_column(ForeignKey("langues.id"))

    # --- CIBLAGE : les colonnes qui construisent la requête SQL ---
    # decalage_jours est SIGNÉ (SmallInteger, pas UNSIGNED) : les
    # remerciements utilisent -2. Un type non signé refuserait la valeur.
    decalage_jours: Mapped[int] = mapped_column(SmallInteger, default=1)
    mode_produits: Mapped[str] = mapped_column(String(10), default="INCLURE")
    groupe_produit_id: Mapped[int | None] = mapped_column(
        ForeignKey("groupes_produits.id")
    )
    exiger_passage: Mapped[bool] = mapped_column(Boolean, default=False)
    exiger_seance: Mapped[bool] = mapped_column(Boolean, default=False)

    # --- IMPORT : comment et où envoyer les contacts ---
    format_import_id: Mapped[int] = mapped_column(Integer)
    template_sql_id: Mapped[int] = mapped_column(Integer)
    sql_personnalise: Mapped[str | None] = mapped_column(Text)  # mode expert (admin)
    vider_liste_avant: Mapped[bool] = mapped_column(Boolean, default=True)
    seuil_min_contacts: Mapped[int] = mapped_column(Integer, default=1)
    contacts_test_actifs: Mapped[bool] = mapped_column(Boolean, default=True)

    # --- PILOTAGE : état et déclenchement ---
    tag_bi: Mapped[str] = mapped_column(String(120))
    tag_brevo: Mapped[str | None] = mapped_column(String(120))
    actif: Mapped[bool] = mapped_column(Boolean, default=False)  # LE ON/OFF
    planification_id: Mapped[int | None] = mapped_column(Integer)
    ordre_execution: Mapped[int] = mapped_column(Integer, default=100)
    derniere_validation: Mapped[datetime | None] = mapped_column(DateTime)

    # supprime = suppression LOGIQUE : la campagne disparaît de l'écran
    # mais reste en base, pour ne jamais perdre son historique/statistiques.
    supprime: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[int | None] = mapped_column(Integer)
    updated_by: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # --- RELATIONS : remplacent les jointures SQL ---
    # Écrire « campagne.type.libelle » suffit : SQLAlchemy va chercher
    # tout seul dans l'autre table. Plus besoin d'écrire de JOIN.
    type: Mapped[TypeCampagne] = relationship(back_populates="campagnes")
    liste_brevo: Mapped[ListeBrevo] = relationship()
    langue: Mapped[Langue | None] = relationship()
    groupe_produit: Mapped[GroupeProduit | None] = relationship()

    # secondary = passe par la table de liaison campagne_produits
    produits: Mapped[list[Produit]] = relationship(
        secondary=campagne_produits,
        order_by=Produit.id,
    )

    # --- VALEURS CALCULÉES (@property) ---
    # Elles n'existent PAS en base : elles sont calculées à la volée
    # quand on les lit. Pratiques pour l'affichage.


    @property
    def sens_decalage(self) -> str:
        """« J+1 » ou « J-2 », du point de vue du client."""
        signe = "+" if self.decalage_jours > 0 else ""
        return f"J{signe}{self.decalage_jours}"

    @property
    def nb_produits(self) -> int:
        """Nombre de produits concernés, groupe compris."""
        return len(self.produits_effectifs)

    @property
    def produits_effectifs(self) -> list[Produit]:
        """Tous les produits concernés : ceux du groupe + les individuels.

        Le moteur s'en servira pour construire le IN (...) ou le
        NOT IN (...) selon mode_produits.
        """
        vus: dict[int, Produit] = {}
        if self.groupe_produit:
            for p in self.groupe_produit.produits:
                vus[p.id] = p
        for p in self.produits:
            vus[p.id] = p
        return sorted(vus.values(), key=lambda p: p.id)

    def __repr__(self) -> str:
        return f"<Campagne {self.code} {'ON' if self.actif else 'OFF'}>"
