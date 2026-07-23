"""
Configuration de l'application.

Toute la configuration vient du fichier .env, jamais du code.

Différence avec l'approche actuelle (os.getenv un peu partout) :
  - une variable manquante empêche le DÉMARRAGE, avec un message clair,
    au lieu de provoquer une erreur incompréhensible plus tard ;
  - les types sont convertis et vérifiés (MYSQL_PORT devient un entier) ;
  - la configuration est chargée une seule fois, pas à chaque appel.

Utilisation :
    from app.core.config import parametres
    print(parametres.mysql_database)
"""

from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# app/backend/ — deux niveaux au-dessus de app/core/config.py
DOSSIER_BACKEND = Path(__file__).resolve().parents[2]
FICHIER_ENV = DOSSIER_BACKEND / ".env"


class Parametres(BaseSettings):
    """Configuration lue depuis le fichier .env."""

    model_config = SettingsConfigDict(
        env_file=FICHIER_ENV,
        env_file_encoding="utf-8",
        case_sensitive=False,   # MYSQL_HOST dans le .env -> mysql_host ici
        extra="ignore",         # une variable inconnue n'empêche pas le démarrage
    )

    # ---------------------------------------------------------------
    #  Base MySQL — OBLIGATOIRES (aucune valeur par défaut)
    # ---------------------------------------------------------------
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_database: str
    mysql_user: str
    mysql_password: str

    # ---------------------------------------------------------------
    #  Sécurité — OBLIGATOIRES
    # ---------------------------------------------------------------
    secret_key: str
    encryption_key: str

    # ---------------------------------------------------------------
    #  Application
    # ---------------------------------------------------------------
    environnement: str = "developpement"
    debug: bool = False
    cors_origins: str = "http://localhost:5173"

    # ---------------------------------------------------------------
    #  SQL Server — facultatifs pour l'instant
    # ---------------------------------------------------------------
    gts_sql_server: str = ""
    gts_sql_database: str = ""
    gts_sql_uid: str = ""
    gts_sql_pwd: str = ""
    gts_sql_driver: str = "ODBC Driver 18 for SQL Server"

    bi_sql_server: str = ""
    bi_sql_database: str = ""
    bi_sql_uid: str = ""
    bi_sql_pwd: str = ""
    bi_sql_driver: str = "ODBC Driver 18 for SQL Server"

    # ---------------------------------------------------------------
    #  LDAP — facultatif pour l'instant
    # ---------------------------------------------------------------
    ldap_actif: bool = False
    ldap_serveur: str = ""
    ldap_base_dn: str = ""
    ldap_bind_dn: str = ""
    ldap_bind_password: str = ""

    # ===============================================================
    #  Vérifications
    # ===============================================================

    @field_validator("secret_key")
    @classmethod
    def verifier_secret_key(cls, valeur: str) -> str:
        if len(valeur) < 32:
            raise ValueError(
                "SECRET_KEY est trop courte (32 caractères minimum). "
                "Générer avec : python -c \"import secrets; "
                "print(secrets.token_urlsafe(48))\""
            )
        return valeur

    @field_validator("encryption_key")
    @classmethod
    def verifier_encryption_key(cls, valeur: str) -> str:
        """Vérifie que la clé est un jeton Fernet valide, dès le démarrage.

        Sans ce contrôle, une clé erronée ne se manifesterait qu'au premier
        déchiffrement d'une clé API Brevo — c'est-à-dire en pleine exécution.
        """
        from cryptography.fernet import Fernet

        try:
            Fernet(valeur.encode())
        except Exception as err:
            raise ValueError(
                "ENCRYPTION_KEY invalide. Générer avec : python -c "
                "\"from cryptography.fernet import Fernet; "
                "print(Fernet.generate_key().decode())\""
            ) from err
        return valeur

    # ===============================================================
    #  Valeurs dérivées
    # ===============================================================

    @property
    def url_mysql(self) -> str:
        """Chaîne de connexion SQLAlchemy.

        Le mot de passe est encodé pour l'URL : sans cela, un caractère
        comme @, : ou / dans le mot de passe casserait la connexion.
        """
        return (
            f"mysql+pymysql://{quote_plus(self.mysql_user)}:"
            f"{quote_plus(self.mysql_password)}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
            f"?charset=utf8mb4"
        )

    @property
    def liste_cors_origins(self) -> list[str]:
        """CORS_ORIGINS est une chaîne séparée par des virgules."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def est_production(self) -> bool:
        return self.environnement.lower() in ("production", "prod")


@lru_cache
def obtenir_parametres() -> Parametres:
    """Charge la configuration une seule fois pour toute la durée de vie
    du processus (le décorateur met le résultat en cache)."""
    if not FICHIER_ENV.exists():
        raise RuntimeError(
            f"Fichier de configuration introuvable : {FICHIER_ENV}\n"
            f"Créer le fichier avec : "
            f"Copy-Item app\\backend\\.env.example app\\backend\\.env"
        )
    return Parametres()


# Instance unique, importable partout
parametres = obtenir_parametres()
