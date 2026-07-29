r"""
test_extraction.py — teste l'EXTRACTION d'une campagne sur GTS.

Ce script :
  1. demande la requête d'une campagne au sql_builder (adaptatif)
  2. l'exécute sur GTS (le vrai serveur)
  3. AFFICHE les contacts extraits (nombre + aperçu)

Il ne fait :
  ❌ AUCUN accès Brevo (le mot n'apparaît nulle part)
  ❌ AUCUNE écriture (que du SELECT + une table temporaire)
  ✅ juste : "qui la requête remonte-t-elle ?"

Campagne testée : voir CODE_CAMPAGNE ci-dessous.

Lancement :
  app\backend\.venv\Scripts\python.exe app\backend\test_extraction.py
"""

import os
import pathlib
import sys

import pyodbc
from dotenv import load_dotenv

# Permet d'importer app.moteur.sql_builder et app.models
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from sqlalchemy import select, text
from sqlalchemy.orm import selectinload

from app.core.database import Session
from app.models import Campagne, GroupeProduit
from app.moteur.sql_builder import construire_requetes

# --- La campagne à extraire ---
CODE_CAMPAGNE = "REM_GENERIQUE"

# --- Accès GTS (depuis le .env) ---
load_dotenv(pathlib.Path(__file__).resolve().parent / ".env")


def connexion_gts():
    """Ouvre la connexion à GTS (mêmes réglages que le test de connexion)."""
    chaine = (
        f"DRIVER={{{os.getenv('GTS_SQL_DRIVER', 'ODBC Driver 18 for SQL Server')}}};"
        f"SERVER={os.getenv('GTS_SQL_SERVER')};"
        f"DATABASE={os.getenv('GTS_SQL_DATABASE')};"
        f"UID={os.getenv('GTS_SQL_UID')};"
        f"PWD={os.getenv('GTS_SQL_PWD')};"
        f"Encrypt=yes;TrustServerCertificate=yes;"
    )
    return pyodbc.connect(chaine, timeout=15)


def charger_campagne(session, code):
    """Charge la campagne avec ses relations (pour le sql_builder)."""
    return session.scalars(
        select(Campagne).where(Campagne.code == code).options(
            selectinload(Campagne.type),
            selectinload(Campagne.langue),
            selectinload(Campagne.groupe_produit).selectinload(GroupeProduit.produits),
            selectinload(Campagne.produits),
        )
    ).first()


def contacts_test(session, campagne_id):
    """Les contacts de test rattachés à la campagne (toi + Othmane)."""
    r = session.execute(
        text(
            "SELECT ct.nom, ct.prenom, ct.email, ct.telephone "
            "FROM campagne_contacts_test cct "
            "JOIN contacts_test ct ON ct.id = cct.contact_test_id "
            "WHERE cct.campagne_id = :cid AND ct.actif = 1"
        ),
        {"cid": campagne_id},
    )
    return [dict(row._mapping) for row in r]


def main():
    print("=" * 60)
    print(f"  TEST EXTRACTION — {CODE_CAMPAGNE}")
    print("=" * 60)

    # 1. On récupère la campagne + on construit ses requêtes (via MySQL)
    with Session() as s:
        campagne = charger_campagne(s, CODE_CAMPAGNE)
        if campagne is None:
            print(f"ERREUR : campagne {CODE_CAMPAGNE} introuvable en base")
            return
        cts = contacts_test(s, campagne.id)
        requete_temp, requete_final = construire_requetes(campagne, cts)

    print(f"  Type    : {campagne.type.libelle}")
    print(f"  Langue  : {campagne.langue.code if campagne.langue else 'aucune'}")
    print(f"  Produits: {len(campagne.produits_effectifs)}")
    print("\nConnexion à GTS puis exécution des requêtes...\n")

    # 2. On exécute sur GTS
    try:
        conn = connexion_gts()
    except pyodbc.Error as err:
        print("❌ Connexion GTS échouée :", err)
        return

    try:
        cur = conn.cursor()

        # a) requête TEMP : crée #TempResult (ne renvoie aucune ligne)
        cur.execute(requete_temp)

        # b) requête FINALE : renvoie les contacts (+ contacts de test)
        cur.execute(requete_final)

        # On récupère les lignes. Si #TempResult est vide, il peut n'y
        # avoir aucun résultat -> on gère ce cas proprement.
        try:
            lignes = cur.fetchall()
            colonnes = [c[0] for c in cur.description]
        except pyodbc.ProgrammingError:
            lignes = []
            colonnes = []

    except pyodbc.Error as err:
        print("❌ Erreur pendant l'exécution :", err)
        conn.close()
        return

    conn.close()

    # 3. On affiche le résultat
    print(f"✅ {len(lignes)} contact(s) extrait(s).\n")

    if not lignes:
        print("   (aucune visite ne correspond à cette date — c'est possible)")
        return

    # En-tête
    print("   " + " | ".join(colonnes))
    print("   " + "-" * 70)
    # On affiche au plus 15 lignes
    for ligne in lignes[:15]:
        valeurs = [str(v) if v is not None else "" for v in ligne]
        print("   " + " | ".join(valeurs))
    if len(lignes) > 15:
        print(f"   ... et {len(lignes) - 15} de plus")

    print("\n   → Rien n'a été envoyé à Brevo. C'est juste un aperçu.")


if __name__ == "__main__":
    main()