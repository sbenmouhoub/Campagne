"""
moteur.py — le chef d'orchestre qui EXÉCUTE une campagne.

Il ne fait rien lui-même : il enchaîne les briques déjà prouvées.

  construire_requetes()  (sql_builder)  -> fabrique les 2 requêtes
  connexion_gts()        (connexions)   -> extrait les contacts de GTS
  ligne_gts_vers_brevo()                -> transforme au format Brevo
  vider_liste / importer_contact (connexions) -> envoie vers Brevo

GARDE-FOUS (barrières anti-accident) :
  - mode_test=True PAR DÉFAUT : il faut forcer mode_test=False pour envoyer.
  - seuil minimum : si trop peu de contacts réels, aucun envoi.
  - lignes_simulees : donner des contacts « comme si » extraits de GTS
                      (test) -> le moteur saute GTS.
  - liste_forcee : forcer la liste de destination (ex : 197 en test).
En production : on n'utilise NI lignes_simulees NI liste_forcee.
"""

import time

from sqlalchemy import select, text
from sqlalchemy.orm import Session as SessionType
from sqlalchemy.orm import selectinload

from app.core.database import Session
from app.models import Campagne, GroupeProduit
from app.moteur.connexions import (
    BrevoError,
    compter_contacts_liste,
    connexion_gts,
    importer_contact,
    vider_liste,
)
from app.moteur.sql_builder import construire_requetes

# Secondes d'attente après un vidage (Brevo applique la suppression
# de façon asynchrone : on lui laisse le temps avant de réimporter).
ATTENTE_VIDAGE = 60


class MoteurError(RuntimeError):
    """Erreur claire pendant l'exécution d'une campagne."""


# =====================================================================
#  LA SOUDURE : transforme UNE ligne GTS en contact Brevo.
#  La transformation est une décision métier -> elle vit dans le moteur.
# =====================================================================
def ligne_gts_vers_brevo(donnees: dict, liste_id: int) -> dict:
    """donnees = une ligne GTS (associée à ses noms de colonnes).

    Range chaque info GTS dans le champ Brevo attendu, et range le
    contact dans la liste `liste_id`.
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
        "listIds": [liste_id],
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
    """Les contacts de test de la campagne (si activés), depuis la base."""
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
            lignes, colonnes = [], []   # #TempResult vide
        return colonnes, lignes
    finally:
        conn.close()


# =====================================================================
#  LA FONCTION PRINCIPALE — exécute UNE campagne.
# =====================================================================
def executer_campagne(
    campagne_id: int,
    mode_test: bool = True,
    lignes_simulees: list[dict] | None = None,
    liste_forcee: int | None = None,
) -> dict:
    """Exécute une campagne de bout en bout et renvoie un bilan.

    mode_test=True (défaut)  -> extrait + transforme, AUCUN envoi.
    mode_test=False          -> envoie vraiment (vider + importer).

    lignes_simulees (test)   -> contacts « comme si » extraits de GTS
                                (le moteur saute GTS).
    liste_forcee (test)      -> liste de destination forcée (ex : 197).
    """
    session = Session()
    try:
        # Charger la campagne
        campagne = _charger_campagne(session, campagne_id)
        if campagne is None:
            raise MoteurError(f"Campagne {campagne_id} introuvable.")

        # Liste de destination : forcée (test) ou celle de la campagne (prod)
        liste_cible = (
            liste_forcee if liste_forcee is not None
            else campagne.liste_brevo.list_id_brevo
        )

        # 1. Récupérer les contacts : simulés (test) ou extraits de GTS (prod)
        if lignes_simulees is not None:
            donnees_contacts = lignes_simulees          # interrupteur test : saute GTS
        else:
            contacts_test = _contacts_test(session, campagne)
            requete_temp, requete_final = construire_requetes(campagne, contacts_test)
            colonnes, lignes = _extraire_gts(requete_temp, requete_final)
            donnees_contacts = [dict(zip(colonnes, l)) for l in lignes]

        # 2. Transformer au format Brevo
        contacts_brevo = [ligne_gts_vers_brevo(d, liste_cible) for d in donnees_contacts]
        nb = len(contacts_brevo)

        # 3. Bilan de base (complété plus bas)
        bilan = {
            "campagne_id": campagne.id,
            "code": campagne.code,
            "liste_cible": liste_cible,
            "mode_test": mode_test,
            "nb_contacts": nb,
            "envoye": False,
            "nb_charges": 0,
            "raison": None,
            "erreurs": [],
        }

        # 4. GARDE-FOU mode test : on s'arrête AVANT tout envoi
        if mode_test:
            bilan["raison"] = "mode test (aucun envoi)"
            return bilan

        # 5. GARDE-FOU seuil : trop peu de contacts réels -> aucun envoi.
        #    (ignoré si contacts simulés : pas de vraie requête à protéger)
        if lignes_simulees is None and nb < campagne.seuil_min_contacts:
            bilan["raison"] = f"seuil non atteint ({nb} < {campagne.seuil_min_contacts})"
            return bilan

        # 6. Vidage de la liste (si la campagne le demande ET si elle a des contacts)
        if campagne.vider_liste_avant and compter_contacts_liste(liste_cible):
            vider_liste(liste_cible)
            time.sleep(ATTENTE_VIDAGE)   # laisser Brevo digérer

        # 7. Import réel, contact par contact
        for c in contacts_brevo:
            try:
                importer_contact(c)
                bilan["nb_charges"] += 1
            except BrevoError as e:
                bilan["erreurs"].append(str(e))

        bilan["envoye"] = True
        return bilan
    finally:
        session.close()