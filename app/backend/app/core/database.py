"""
Connexion à la base MySQL.

Trois éléments sont définis ici :

  moteur          le pool de connexions, créé une seule fois au démarrage
  Session         la fabrique de sessions (une session par requête HTTP)
  Base            la classe mère de tous les modèles (fichier models/)

Pourquoi un pool plutôt qu'une connexion par appel ?
  Le code actuel ouvre puis ferme une connexion à chaque fonction
  (ON_OFF_VG, import_contacts, cnx_bi...). Pour un script quotidien
  c'est sans conséquence. Pour une API qui reçoit des dizaines de
  requêtes, chaque ouverture coûterait 50 à 200 ms.
"""

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import parametres


# ---------------------------------------------------------------------
#  Le moteur : le pool de connexions
# ---------------------------------------------------------------------
moteur = create_engine(
    parametres.url_mysql,

    # --- Dimensionnement du pool ---
    pool_size=5,          # connexions maintenues ouvertes en permanence
    max_overflow=10,      # connexions supplémentaires tolérées en pointe
    pool_timeout=30,      # attente max (secondes) si le pool est saturé

    # --- Robustesse ---
    # MySQL ferme les connexions inactives au bout de wait_timeout
    # (8 heures par défaut). Sans ces deux réglages, la première
    # requête du matin échouerait sur « MySQL server has gone away ».
    pool_pre_ping=True,   # teste la connexion avant de la donner
    pool_recycle=3600,    # recycle toute connexion vieille d'une heure

    # --- Divers ---
    echo=False,           # passer à True pour voir le SQL généré
    future=True,
)


# ---------------------------------------------------------------------
#  La fabrique de sessions
# ---------------------------------------------------------------------
Session = sessionmaker(
    bind=moteur,
    autocommit=False,     # on valide explicitement
    autoflush=False,      # pas d'envoi automatique avant chaque requête
    expire_on_commit=False,  # les objets restent lisibles après commit
)


# ---------------------------------------------------------------------
#  La classe mère des modèles
# ---------------------------------------------------------------------
class Base(DeclarativeBase):
    """Toutes les tables héritent de cette classe.

    C'est elle qui permet à SQLAlchemy de connaître la structure
    de la base et de traduire les objets Python en SQL.
    """


# ---------------------------------------------------------------------
#  Dépendance FastAPI : une session par requête HTTP
# ---------------------------------------------------------------------
def obtenir_session() -> Generator[Session, None, None]:
    """Fournit une session, et garantit sa fermeture.

    Déroulement pour chaque requête HTTP :
        session ouverte  ->  traitement  ->  COMMIT si succès
                                          ->  ROLLBACK si erreur
                                          ->  fermeture dans tous les cas

    Le ROLLBACK automatique évite qu'un traitement interrompu
    laisse la base à moitié modifiée.
    """
    session = Session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


# ---------------------------------------------------------------------
#  Vérification de la connexion
# ---------------------------------------------------------------------
def verifier_connexion() -> dict:
    """Teste la connexion et renvoie quelques informations.

    Appelée au démarrage du serveur : mieux vaut échouer tout de
    suite avec un message clair qu'à la première requête d'un
    utilisateur.
    """
    with moteur.connect() as cx:
        return {
            "version": cx.execute(text("SELECT VERSION()")).scalar(),
            "base": cx.execute(text("SELECT DATABASE()")).scalar(),
            "utilisateur": cx.execute(text("SELECT CURRENT_USER()")).scalar(),
            "tables": cx.execute(
                text(
                    "SELECT COUNT(*) FROM information_schema.tables "
                    "WHERE table_schema = DATABASE()"
                )
            ).scalar(),
        }
