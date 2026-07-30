"""
connexions.py — les connexions du moteur (GTS pour l'instant).

Range au propre la logique de connexion prouvée dans les scripts de
test. Le moteur et la route « Tester » l'utilisent au lieu de dupliquer
le code de connexion partout.

  connexion_gts()          → ouvre une connexion à SQL Server GTS (lecture)
  compter_contacts_liste() → nombre de contacts d'une liste Brevo
  vider_liste()            → retire tous les contacts d'une liste Brevo
  importer_contact()       → crée / met à jour un contact Brevo

Les accès sont lus depuis la configuration de l'app (config.py), qui les
charge depuis le .env AU DÉMARRAGE. Si tu modifies le .env, il faut donc
REDÉMARRER le backend pour qu'il prenne les nouveaux accès.

GTS = une vraie connexion (pyodbc). Brevo = une API web : pas de
connexion à ouvrir, juste des appels HTTP avec la clé API.
"""

import pyodbc    # librairie pour parler à SQL Server (GTS)
import requests  # pour parler à l'API web de Brevo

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


# =====================================================================
#  BREVO — l'API web d'envoi. Pas de connexion à ouvrir/fermer :
#  chaque fonction fait un appel HTTP avec la clé API dans l'en-tête.
# =====================================================================

# URL de base de l'API Brevo (toutes les routes partent de là).
_BREVO_BASE = "https://api.brevo.com/v3"


class BrevoError(RuntimeError):
    """Erreur claire quand un appel à Brevo échoue."""


def _entete_brevo() -> dict:
    """Construit l'en-tête des appels Brevo (avec la clé API).

    Lève BrevoError si la clé n'est pas renseignée dans le .env.
    """
    if not parametres.brevo_api_key:  # sécurité : la clé doit exister
        raise BrevoError(
            "Clé API Brevo non configurée (BREVO_API_KEY dans le .env, "
            "puis redémarrer le backend)."
        )
    return {
        "api-key": parametres.brevo_api_key,
        "content-type": "application/json",
        "accept": "application/json",
    }


def compter_contacts_liste(liste_id: int) -> int | None:
    """Renvoie le nombre de contacts d'une liste Brevo (None si erreur)."""
    reponse = requests.get(                          # GET = on lit la fiche de la liste
        f"{_BREVO_BASE}/contacts/lists/{liste_id}",
        headers=_entete_brevo(), timeout=15,
    )
    if reponse.status_code == 200:
        return reponse.json().get("totalSubscribers")  # totalSubscribers = nb de contacts
    return None


def vider_liste(liste_id: int) -> None:
    """Retire TOUS les contacts d'une liste Brevo.

    Ne lève rien si la liste est déjà vide (Brevo renvoie alors une
    erreur 400 qu'on ignore). Lève BrevoError sur un vrai échec.
    """
    reponse = requests.post(                         # POST remove = retirer de la liste
        f"{_BREVO_BASE}/contacts/lists/{liste_id}/contacts/remove",
        json={"all": True},          # "all" = tous les contacts de la liste
        headers=_entete_brevo(), timeout=30,
    )
    if reponse.status_code in (200, 201, 204):   # vidage lancé / ok
        return
    # 400 "already removed" = liste déjà vide -> ce n'est pas une erreur.
    if reponse.status_code == 400 and "already removed" in reponse.text:
        return
    raise BrevoError(
        f"Échec du vidage de la liste {liste_id} : {reponse.text[:200]}"
    )


def importer_contact(corps: dict) -> None:
    """Crée ou met à jour UN contact Brevo (le corps est déjà prêt).

    Le corps contient email, attributes, listIds, updateEnabled — il est
    fabriqué par le moteur (transformation GTS -> Brevo). Lève BrevoError
    si l'import échoue.
    """
    reponse = requests.post(                         # POST /contacts = créer OU mettre à jour
        f"{_BREVO_BASE}/contacts",
        json=corps, headers=_entete_brevo(), timeout=15,
    )
    # 201 = créé, 204 = mis à jour.
    if reponse.status_code not in (201, 204):
        raise BrevoError(
            f"Échec de l'import de {corps.get('email')} : {reponse.text[:200]}"
        )