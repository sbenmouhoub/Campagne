"""
Lanceur de scripts SQL.

Pourquoi ce script plutôt qu'un simple `mysql < fichier.sql` ?
  Le tube « | » de PowerShell réencode le texte dans la page de code
  de la console (Windows-1252) avant de le transmettre à mysql.exe.
  Tous les caractères accentués sont alors perdus.
  Ici, le fichier est lu en UTF-8 et transmis tel quel à MySQL.

Il lit aussi les identifiants dans app/backend/.env : plus de mot de
passe à saisir, et aucun secret en clair dans la ligne de commande.

Utilisation :
    python executer.py 01_langues_produits.sql
    python executer.py 01_langues_produits.sql 02_briques_sql.sql
    python executer.py --etat
"""

import os
import sys
import pathlib

import pymysql
from pymysql.constants import CLIENT
from dotenv import load_dotenv

DOSSIER = pathlib.Path(__file__).resolve().parent
ENV = DOSSIER.parent / "backend" / ".env"


def connexion():
    """Ouvre une connexion MySQL en UTF-8, multi-instructions activées."""
    if not ENV.exists():
        raise SystemExit(f"Fichier introuvable : {ENV}")

    load_dotenv(ENV)
    return pymysql.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", 3306)),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),
        charset="utf8mb4",
        client_flag=CLIENT.MULTI_STATEMENTS,
        autocommit=True,
    )


def afficher_resultat(curseur):
    """Affiche les lignes renvoyées par une instruction SELECT."""
    if not curseur.description:
        return
    colonnes = [c[0] for c in curseur.description]
    lignes = curseur.fetchall()
    if not lignes:
        return

    largeurs = [
        max(len(str(col)), *(len(str(l[i])) for l in lignes))
        for i, col in enumerate(colonnes)
    ]
    print("  " + "  ".join(c.ljust(largeurs[i]) for i, c in enumerate(colonnes)))
    print("  " + "  ".join("-" * w for w in largeurs))
    for ligne in lignes:
        print("  " + "  ".join(str(v).ljust(largeurs[i]) for i, v in enumerate(ligne)))
    print()


def executer(chemin: pathlib.Path):
    sql = chemin.read_text(encoding="utf-8")
    print(f"\n=== {chemin.name} ===")

    with connexion() as cx:
        with cx.cursor() as cur:
            cur.execute(sql)
            afficher_resultat(cur)
            while cur.nextset():
                afficher_resultat(cur)

    print(f"OK  {chemin.name}")


def etat():
    """Affiche les tables présentes et leur nombre de lignes."""
    with connexion() as cx:
        with cx.cursor() as cur:
            cur.execute(
                "SELECT TABLE_NAME, TABLE_ROWS, TABLE_COMMENT "
                "FROM information_schema.TABLES "
                "WHERE TABLE_SCHEMA = DATABASE() ORDER BY TABLE_NAME"
            )
            lignes = cur.fetchall()

    if not lignes:
        print("Aucune table dans la base.")
        return

    print(f"\n{len(lignes)} table(s) :\n")
    print(f"  {'Table':24} {'Lignes':>7}  Description")
    print(f"  {'-' * 24} {'-' * 7}  {'-' * 50}")
    for nom, nb, com in lignes:
        print(f"  {nom:24} {nb or 0:>7}  {com}")
    print()


if __name__ == "__main__":
    args = sys.argv[1:]

    if not args or args[0] in ("--etat", "-e"):
        etat()
        sys.exit(0)

    for nom in args:
        chemin = DOSSIER / nom
        if not chemin.exists():
            raise SystemExit(f"Fichier introuvable : {chemin}")
        executer(chemin)
