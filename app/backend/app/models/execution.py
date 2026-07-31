"""
Journal des exécutions de campagnes.

Chaque passage du moteur (executer_campagne) laisse une ligne ici :
quand, quelle campagne, combien de contacts, succès ou erreur, durée.
C'est le carnet de bord qui alimentera le tableau de bord et le rapport.
"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Execution(Base):
    __tablename__ = "executions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    campagne_id: Mapped[int] = mapped_column(ForeignKey("campagnes.id"))

    # cron / manuel / test / api
    declencheur: Mapped[str] = mapped_column(String(10), default="manuel")

    # Simple entier (pas de ForeignKey) : le modèle Utilisateur n'existe
    # pas encore. Reste NULL tant que l'authentification n'est pas branchée.
    user_id: Mapped[int | None] = mapped_column(Integer)
    mode_test: Mapped[bool] = mapped_column(Boolean, default=False)

    # en_attente / en_cours / succes / erreur / annule / ignore
    statut: Mapped[str] = mapped_column(String(15), default="en_attente")

    date_debut: Mapped[datetime | None] = mapped_column(DateTime)
    date_fin: Mapped[datetime | None] = mapped_column(DateTime)
    duree_secondes: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    # Les chiffres qui alimentent le tableau de bord
    nb_contacts_gts: Mapped[int | None] = mapped_column(Integer)
    nb_contacts_charges: Mapped[int | None] = mapped_column(Integer)
    nb_contacts_supprimes: Mapped[int | None] = mapped_column(Integer)

    brevo_process_id: Mapped[str | None] = mapped_column(String(60))
    message_erreur: Mapped[str | None] = mapped_column(Text)
    sql_execute: Mapped[str | None] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    def __repr__(self) -> str:
        return f"<Execution {self.id} campagne={self.campagne_id} statut={self.statut}>"