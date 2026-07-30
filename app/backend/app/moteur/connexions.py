"""
connexions.py — les connexions du moteur (GTS pour l'instant).

Range au propre la logique de connexion prouvée dans les scripts de
test. Le moteur et la route « Tester » l'utilisent au lieu de dupliquer
le code de connexion partout.

  connexion_gts()  → ouvre une connexion à SQL Server GTS (lecture)

Les accès sont lus depuis la configuration de l'app (config.py), qui les
charge depuis le .env AU DÉMARRAGE. Si tu modifies le .env, il faut donc
REDÉMARRER le backend pour qu'il prenne les nouveaux accès.

La partie Brevo sera ajoutée ici quand on soudera l'envoi.
"""

import pyodbc  # librairie pour parler à SQL Server (GTS)

from app.core.config import parametres  # accès lus depuis le .env (jamais en dur)


class ConnexionGtsError(RuntimeError):
    """Erreur claire quand la connexion GTS échoue."""


def _chaine_gts() -> str:
    """Construit la chaîne de connexion ODBC vers GTS.

    TrustServerCertificate=yes : accepte le certificat du serveur interne
    sans le valider (sinon le Driver 18 refuserait la connexion).
    """
    return (
        f"DRIVER={{{parametres.gts_sql_driver}}};"   # le traducteur ODBC (Driver 18)
        f"SERVER={parametres.gts_sql_server};"       # adresse du serveur GTS
        f"DATABASE={parametres.gts_sql_database};"   # la base a ouvrir
        f"UID={parametres.gts_sql_uid};"             # identifiant
        f"PWD={parametres.gts_sql_pwd};"             # mot de passe
        f"Encrypt=yes;TrustServerCertificate=yes;"   # chiffre + accepte le certif interne
    )


def connexion_gts(timeout: int = 15):  # 15s max, sinon on abandonne
    """Ouvre et renvoie une connexion à GTS.

    Lève ConnexionGtsError avec un message lisible si ça échoue
    (accès non configurés, serveur injoignable, mauvais identifiants...).
    À fermer soi-même : conn.close().
    """
    # Sécurité : les accès doivent être renseignés dans le .env.
    manquants = [
        nom
        for nom, val in (
            ("GTS_SQL_SERVER", parametres.gts_sql_server),
            ("GTS_SQL_DATABASE", parametres.gts_sql_database),
            ("GTS_SQL_UID", parametres.gts_sql_uid),
            ("GTS_SQL_PWD", parametres.gts_sql_pwd),
        )
        if not val
    ]
    if manquants:  # au moins un acces vide -> on s'arrete tout de suite
        raise ConnexionGtsError(
            "Accès GTS non configurés dans le .env : "
            + ", ".join(manquants)
            + " (pense à redémarrer le backend après avoir rempli le .env)."
        )

    try:
        return pyodbc.connect(_chaine_gts(), timeout=timeout)  # la vraie connexion
    except pyodbc.Error as err:
        # On transforme l'erreur technique en message clair.
        message = str(err)
        if "Login failed" in message:
            raise ConnexionGtsError("GTS : identifiant ou mot de passe incorrect.") from err
        if "server was not found" in message or "TCP Provider" in message:
            raise ConnexionGtsError(
                "GTS injoignable. Es-tu sur le réseau interne ou le VPN ?"
            ) from err
        if "Cannot open database" in message:
            raise ConnexionGtsError("GTS : nom de base incorrect.") from err
        raise ConnexionGtsError(f"GTS : échec de connexion. {message[:200]}") from err