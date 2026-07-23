"""
Comptes et listes Brevo.

Remplace la variable BREVO_API_KEY du .env, qui ne pouvait porter
qu'une seule valeur alors que chaque compte a sa propre clé.
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, LargeBinary, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class CompteBrevo(Base):
    """Un compte Brevo = une clé API.

    La clé est stockée CHIFFRÉE (colonne binaire). La clé de
    déchiffrement vit dans le .env, jamais en base : lire cette
    table ne donne donc accès à rien.
    """

    __tablename__ = "brevo_comptes"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(String(255))
    api_key_chiffree: Mapped[bytes] = mapped_column(LargeBinary)

    derniere_verif: Mapped[datetime | None] = mapped_column(DateTime)
    statut_verif: Mapped[str] = mapped_column(String(10), default="jamais")
    message_verif: Mapped[str | None] = mapped_column(String(255))

    actif: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    listes: Mapped[list["ListeBrevo"]] = relationship(
        back_populates="compte",
        order_by="ListeBrevo.list_id_brevo",
    )

    @property
    def cle_configuree(self) -> bool:
        """Une clé vide signifie que le compte n'est pas encore utilisable."""
        return bool(self.api_key_chiffree)

    def __repr__(self) -> str:
        return f"<CompteBrevo {self.nom}>"


class ListeBrevo(Base):
    """Liste de contacts Brevo.

    `list_id_brevo` est l'identifiant côté Brevo (6, 7, 13, 18...),
    celui qui était écrit en dur dans campagnes.py sous la clé
    "id_list".
    """

    __tablename__ = "brevo_listes"

    id: Mapped[int] = mapped_column(primary_key=True)
    brevo_compte_id: Mapped[int] = mapped_column(ForeignKey("brevo_comptes.id"))
    list_id_brevo: Mapped[int] = mapped_column(Integer)
    nom: Mapped[str] = mapped_column(String(150))
    dossier_brevo: Mapped[str | None] = mapped_column(String(100))

    nb_contacts_cache: Mapped[int] = mapped_column(Integer, default=0)
    derniere_sync: Mapped[datetime | None] = mapped_column(DateTime)

    actif: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    compte: Mapped[CompteBrevo] = relationship(back_populates="listes")

    def __repr__(self) -> str:
        return f"<ListeBrevo {self.list_id_brevo} — {self.nom}>"
