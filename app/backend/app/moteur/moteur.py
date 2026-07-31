"""
moteur.py — le chef d'orchestre qui EXÉCUTE une campagne.

Il ne fait rien lui-même : il enchaîne les briques déjà prouvées.

  construire_requetes()  (sql_builder)  -> fabrique les 2 requêtes
  connexion_gts()        (connexions)   -> extrait les contacts de GTS
  ligne_gts_vers_brevo()                -> transforme au format Brevo
  vider_liste / importer_contact (connexions) -> envoie vers Brevo

Chaque exécution laisse une TRACE dans la table `executions` (carnet de
bord) : quand, combien de contacts, succès ou erreur, durée.

GARDE-FOUS (barrières anti-accident) :
  - mode_test=True PAR DÉFAUT : il faut forcer mode_test=False pour envoyer.
  - seuil minimum : si trop peu de contacts réels, aucun envoi.
  - lignes_simulees : contacts « comme si » extraits de GTS (test) -> saute GTS.
  - liste_forcee : forcer la liste de destination (ex : 197 en test).
En production : on n'utilise NI lignes_simulees NI liste_forcee.
"""

import time
from datetime import datetime

from sqlalchemy import select, text
from sqlalchemy.orm import Session as SessionType
from sqlalchemy.orm import selectinload

from app.core.database import Session
from app.models import Campagne, Execution, GroupeProduit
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


def _finaliser(session: SessionType, execution, statut: str, debut: datetime, bilan: dict):
    """Met à jour la ligne d'exécution à la fin (le carnet de bord)."""
    fin = datetime.now()
    execution.statut = statut
    execution.date_fin = fin
    execution.duree_secondes = round((fin - debut).total_seconds(), 2)
    execution.nb_contacts_gts = bilan["nb_contacts"]
    execution.nb_contacts_charges = bilan["nb_charges"]
    execution.nb_contacts_supprimes = bilan["nb_supprimes"]
    if bilan["erreurs"]:
        execution.message_erreur = " | ".join(bilan["erreurs"])[:2000]
    session.commit()


# =====================================================================
#  LA FONCTION PRINCIPALE — exécute UNE campagne.
# =====================================================================
def executer_campagne(
    campagne_id: int,
    mode_test: bool = True,
    lignes_simulees: list[dict] | None = None,
    liste_forcee: int | None = None,
    declencheur: str = "manuel",
) -> dict:
    """Exécute une campagne de bout en bout et renvoie un bilan.

    mode_test=True (défaut)  -> extrait + transforme, AUCUN envoi.
    mode_test=False          -> envoie vraiment (vider + importer).

    lignes_simulees (test)   -> contacts « comme si » extraits de GTS.
    liste_forcee (test)      -> liste de destination forcée (ex : 197).
    """
    session = Session()
    debut = datetime.now()
    execution = None
    try:
        # Charger la campagne
        campagne = _charger_campagne(session, campagne_id)
        if campagne is None:
            raise MoteurError(f"Campagne {campagne_id} introuvable.")

        # Carnet de bord : créer la ligne d'exécution (en_cours) et la
        # sauver TOUT DE SUITE, pour qu'elle survive même à un crash.
        execution = Execution(
            campagne_id=campagne.id,
            declencheur=declencheur,
            mode_test=mode_test,
            statut="en_cours",
            date_debut=debut,
        )
        session.add(execution)
        session.commit()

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
            "nb_supprimes": 0,
            "raison": None,
            "erreurs": [],
        }

        # 4. Décider quoi faire (un seul chemin, pas de sortie anticipée)
        if mode_test:
            # GARDE-FOU mode test : on s'arrête AVANT tout envoi
            bilan["raison"] = "mode test (aucun envoi)"
            statut = "succes"
        elif lignes_simulees is None and nb < campagne.seuil_min_contacts:
            # GARDE-FOU seuil : trop peu de contacts réels -> aucun envoi
            bilan["raison"] = f"seuil non atteint ({nb} < {campagne.seuil_min_contacts})"
            statut = "ignore"
        else:
            # Envoi réel : vider (si demandé + liste non vide) puis importer
            if campagne.vider_liste_avant:
                n_avant = compter_contacts_liste(liste_cible)
                if n_avant:
                    vider_liste(liste_cible)
                    bilan["nb_supprimes"] = n_avant
                    time.sleep(ATTENTE_VIDAGE)   # laisser Brevo digérer
            for c in contacts_brevo:
                try:
                    importer_contact(c)
                    bilan["nb_charges"] += 1
                except BrevoError as ex:
                    bilan["erreurs"].append(str(ex))
            bilan["envoye"] = True
            # Erreur seulement si RIEN n'a pu être chargé
            statut = "erreur" if (bilan["erreurs"] and bilan["nb_charges"] == 0) else "succes"

        # 5. Finaliser le carnet de bord
        _finaliser(session, execution, statut, debut, bilan)
        bilan["statut"] = statut          # succes / ignore / erreur
        bilan["execution_id"] = execution.id
        return bilan

    except Exception as e:
        # Trace de l'échec, sans jamais masquer l'erreur d'origine.
        if execution is not None:
            try:
                fin = datetime.now()
                execution.statut = "erreur"
                execution.date_fin = fin
                execution.duree_secondes = round((fin - debut).total_seconds(), 2)
                execution.message_erreur = str(e)[:2000]
                session.commit()
            except Exception:
                session.rollback()
        raise
    finally:
        session.close()


# =====================================================================
#  LE SCRIPT GÉNÉRIQUE — exécute TOUTES les campagnes actives.
# =====================================================================
def executer_toutes(mode_test: bool = True, declencheur: str = "manuel") -> dict:
    """Exécute toutes les campagnes ON, l'une après l'autre.

    Réutilise executer_campagne pour chaque campagne (déjà prouvée).

    ISOLATION DES ERREURS : si une campagne plante, on note l'échec et
    on CONTINUE avec les suivantes — une campagne cassée ne bloque pas
    la journée entière.

    mode_test=True (défaut) -> aucune campagne n'envoie (mode à blanc).
    """
    # 1. Récupérer les ids des campagnes ON, dans l'ordre d'exécution.
    #    (une courte session juste pour lire la liste, puis on la ferme)
    session = Session()
    try:
        ids = list(
            session.scalars(
                select(Campagne.id)
                .where(Campagne.actif.is_(True), Campagne.supprime.is_(False))
                .order_by(Campagne.ordre_execution, Campagne.id)
            ).all()
        )
    finally:
        session.close()

    # 2. Exécuter chaque campagne. Chacune ouvre sa propre session et
    #    laisse sa propre trace. On isole les erreurs ici.
    resultats = []
    for cid in ids:
        try:
            resultats.append(
                executer_campagne(cid, mode_test=mode_test, declencheur=declencheur)
            )
        except Exception as e:
            # La campagne a planté AVANT même d'avoir un bilan -> on note
            # et on continue avec la suivante.
            resultats.append({"campagne_id": cid, "statut": "erreur", "erreur": str(e)})

    # 3. Résumé global
    return {
        "nb_campagnes": len(ids),
        "nb_succes": sum(1 for r in resultats if r.get("statut") == "succes"),
        "nb_ignores": sum(1 for r in resultats if r.get("statut") == "ignore"),
        "nb_erreurs": sum(1 for r in resultats if r.get("statut") == "erreur"),
        "total_charges": sum(r.get("nb_charges", 0) for r in resultats),
        "mode_test": mode_test,
        "resultats": resultats,
    }