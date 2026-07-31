"""
moteur.py — le chef d'orchestre qui EXÉCUTE une campagne.

Il ne fait rien lui-même : il enchaîne les briques déjà prouvées, dans
le bon ordre.

  construire_requetes()  (sql_builder)  -> fabrique les 2 requêtes
  connexion_gts()        (connexions)   -> extrait les contacts de GTS
  ligne_gts_vers_brevo()                -> transforme au format Brevo
  vider_liste / importer_contact (connexions) -> envoie vers Brevo

ÉTAPE 1a (version actuelle) : mode « À BLANC ».
  Il extrait et transforme, mais N'ENVOIE RIEN vers Brevo. Sûr à tester.
  L'envoi réel sera ajouté à l'étape 1b (quand mode_test=False).
"""

from sqlalchemy import select, text
from sqlalchemy.orm import Session as SessionType
from sqlalchemy.orm import selectinload

from app.core.database import Session
from app.models import Campagne, GroupeProduit
from app.moteur.connexions import connexion_gts
from app.moteur.sql_builder import construire_requetes


class MoteurError(RuntimeError):
    """Erreur claire pendant l'exécution d'une campagne."""


# =====================================================================
#  LA SOUDURE : transforme UNE ligne GTS en contact Brevo.
#  La transformation est une décision métier -> elle vit dans le moteur.
# =====================================================================
def ligne_gts_vers_brevo(donnees: dict, campagne) -> dict:
    """donnees = une ligne GTS déjà associée à ses noms de colonnes.

    Range chaque info GTS dans le champ Brevo attendu. La liste de
    destination vient de la campagne (chaque campagne a SA liste).
    """
    return {
        "email": donnees.get("Email"),
        "attributes": {
            "NOM": donnees.get("Nom"),
            "PRENOM": donnees.get("Prenom"),
            "SMS": donnees.get("Telephone_mobile"),
            # Date_visite peut être un objet date -> on force en texte.
            "DATE_VISITE": str(donnees.get("Date_visite") or ""),
            "CRENEAU_HORAIRE": donnees.get("creneau_horaire"),
            # Langue : info interne GTS, pas envoyée à Brevo ici.
        },
        "listIds": [campagne.liste_brevo.list_id_brevo],
        "updateEnabled": True,   # met à jour le contact s'il existe déjà
    }


# =====================================================================
#  Petites étapes internes du moteur
# =====================================================================
def _charger_campagne(session: SessionType, campagne_id: int):
    """Charge la campagne + ses relations (comme la route /tester)."""
    requete = (
        select(Campagne)
        .where(Campagne.id == campagne_id, Campagne.supprime.is_(False))
        .options(
            selectinload(Campagne.type),
            selectinload(Campagne.liste_brevo),
            selectinload(Campagne.langue),
            selectinload(Campagne.groupe_produit).selectinload(GroupeProduit.produits),
            selectinload(Campagne.produits),
        )
    )
    return session.scalars(requete).first()


def _contacts_test(session: SessionType, campagne) -> list[dict]:
    """Les contacts de test de la campagne (si activés), depuis la base.

    Renvoie [] si la campagne n'utilise pas les contacts de test.
    """
    if not campagne.contacts_test_actifs:
        return []
    lignes = session.execute(
        text(
            "SELECT ct.nom, ct.prenom, ct.email, ct.telephone "
            "FROM campagne_contacts_test cct "
            "JOIN contacts_test ct ON ct.id = cct.contact_test_id "
            "WHERE cct.campagne_id = :cid AND ct.actif = 1"
        ),
        {"cid": campagne.id},
    )
    return [dict(row._mapping) for row in lignes]


def _extraire_gts(requete_temp: str, requete_final: str):
    """Exécute les 2 requêtes sur GTS et renvoie (colonnes, lignes).

    Lecture seule. Lève ConnexionGtsError si GTS est injoignable.
    """
    conn = connexion_gts()
    try:
        cur = conn.cursor()
        cur.execute(requete_temp)   # crée #TempResult (aucune ligne renvoyée)
        cur.execute(requete_final)  # renvoie les contacts
        try:
            lignes = cur.fetchall()
            colonnes = [c[0] for c in cur.description]
        except Exception:
            # #TempResult vide : pas de résultat à lire.
            lignes, colonnes = [], []
        return colonnes, lignes
    finally:
        conn.close()


# =====================================================================
#  LA FONCTION PRINCIPALE — exécute UNE campagne.
# =====================================================================
def executer_campagne(campagne_id: int, mode_test: bool = True) -> dict:
    """Exécute une campagne de bout en bout et renvoie un bilan.

    ÉTAPE 1a : mode « à blanc » -> on extrait et on transforme, mais on
    N'ENVOIE RIEN vers Brevo. L'envoi réel viendra à l'étape 1b.
    """
    session = Session()
    try:
        # 1. Charger la campagne
        campagne = _charger_campagne(session, campagne_id)
        if campagne is None:
            raise MoteurError(f"Campagne {campagne_id} introuvable.")

        # 2. Les contacts de test (si activés pour cette campagne)
        contacts_test = _contacts_test(session, campagne)

        # 3. Fabriquer les 2 requêtes SQL
        requete_temp, requete_final = construire_requetes(campagne, contacts_test)

        # 4. Extraire les contacts depuis GTS
        colonnes, lignes = _extraire_gts(requete_temp, requete_final)

        # 5. Transformer chaque ligne GTS -> contact Brevo (la soudure)
        contacts_brevo = [
            ligne_gts_vers_brevo(dict(zip(colonnes, ligne)), campagne)
            for ligne in lignes
        ]

        # 6. (Étape 1b viendra ici : vider la liste + importer si not mode_test)
        #    Pour l'instant, mode à blanc : AUCUN envoi.

        # 7. Renvoyer le bilan
        return {
            "campagne_id": campagne.id,
            "code": campagne.code,
            "liste_brevo": campagne.liste_brevo.list_id_brevo,
            "nb_contacts_gts": len(lignes),
            "nb_contacts_prets": len(contacts_brevo),
            "mode_test": mode_test,
            "envoye": False,   # étape 1a : jamais d'envoi
            "contacts": contacts_brevo,   # pour inspection
        }
    finally:
        session.close()