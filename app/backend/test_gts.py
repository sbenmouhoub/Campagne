r"""
test_gts.py — teste UNIQUEMENT la connexion à la base GTS.

Ce script ne fait QUE frapper à la porte de GTS pour voir si elle
s'ouvre. Il ne fait :
  ❌ AUCUNE requête d'extraction de contacts
  ❌ AUCUN accès à Brevo
  ✅ juste : "est-ce que je peux me connecter ?"

Lancement :
  app\backend\.venv\Scripts\python.exe app\backend\test_gts.py
"""

import os
import pathlib

import pyodbc
from dotenv import load_dotenv

# On lit les accès GTS depuis le .env
load_dotenv(pathlib.Path(__file__).resolve().parent / ".env")

SERVEUR = os.getenv("GTS_SQL_SERVER")
BASE = os.getenv("GTS_SQL_DATABASE")
LOGIN = os.getenv("GTS_SQL_UID")
MDP = os.getenv("GTS_SQL_PWD")
DRIVER = os.getenv("GTS_SQL_DRIVER", "ODBC Driver 18 for SQL Server")


def chaine_connexion() -> str:
    """Construit la chaîne de connexion ODBC.

    TrustServerCertificate=yes : accepte le certificat du serveur sans
    le valider (fréquent sur un serveur interne sans certificat officiel).
    Sans ça, le Driver 18 refuserait la connexion.
    """
    return (
        f"DRIVER={{{DRIVER}}};"
        f"SERVER={SERVEUR};"
        f"DATABASE={BASE};"
        f"UID={LOGIN};"
        f"PWD={MDP};"
        f"Encrypt=yes;"
        f"TrustServerCertificate=yes;"
    )


def main():
    print("=" * 55)
    print("  TEST DE CONNEXION À GTS")
    print("=" * 55)
    print(f"  Serveur : {SERVEUR}")
    print(f"  Base    : {BASE}")
    print(f"  Login   : {LOGIN}")
    print()

    if not all([SERVEUR, BASE, LOGIN, MDP]):
        print("ERREUR : des variables GTS_* sont vides dans le .env")
        return

    print("Tentative de connexion... (timeout 10 s)")
    try:
        # timeout : abandonne après 10 s si le serveur est injoignable
        conn = pyodbc.connect(chaine_connexion(), timeout=10)
    except pyodbc.Error as err:
        print("\n❌ ÉCHEC de la connexion")
        print("   ", err)
        print("\n   Pistes selon le message :")
        print("     • 'Login failed'        -> login / mot de passe incorrect")
        print("     • 'server was not found' -> serveur injoignable (réseau / VPN ?)")
        print("     • 'Cannot open database' -> nom de base incorrect")
        print("     • 'SSL' / 'certificate'  -> à voir ensemble (chiffrement)")
        return

    # Connexion réussie : on lit quelques infos (lecture seule, sans risque)
    try:
        cur = conn.cursor()
        cur.execute("SELECT @@VERSION, DB_NAME(), SUSER_NAME()")
        version, base_courante, utilisateur = cur.fetchone()
        print("\n✅ CONNEXION RÉUSSIE")
        print(f"   Base courante : {base_courante}")
        print(f"   Utilisateur   : {utilisateur}")
        print(f"   Version SQL   : {version.splitlines()[0]}")
        print("\n   → GTS est joignable. On peut passer à l'extraction.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()