"""
Journal des modifications de campagnes.

Chaque création, modification, activation ou désactivation y laisse
une ligne. C'est ce qui permet de répondre plus tard à la question
« qui a désactivé cette campagne, quand, et pourquoi ? ».
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class CampagneHistorique(Base):
    __tablename__ = "campagne_historique"

    id: Mapped[int] = mapped_column(primary_key=True)
    campagne_id: Mapped[int] = mapped_column(ForeignKey("campagnes.id"))

    # Simple entier, sans ForeignKey côté Python : le modèle Utilisateur
    # n'existe pas encore. La contrainte reste appliquée par MySQL.
    # Restera NULL tant que l'authentification ne sera pas branchée.
    user_id: Mapped[int | None] = mapped_column(Integer)

    action: Mapped[str] = mapped_column(String(20))
    champ: Mapped[str | None] = mapped_column(String(60))
    ancienne_valeur: Mapped[str | None] = mapped_column(Text)
    nouvelle_valeur: Mapped[str | None] = mapped_column(Text)
    motif: Mapped[str | None] = mapped_column(String(255))

    horodatage: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<Historique {self.action} campagne={self.campagne_id}>"
