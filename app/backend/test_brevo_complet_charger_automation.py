r"""
test_brevo_complet.py — test COMPLET du flux Brevo, SANS GTS.

But : reproduire le VRAI flux de production avec des contacts LOCAUX.
  vider la liste 197 -> importer les contacts -> l'automatisation Brevo
  envoie le template 422 -> on recoit le mail.

Le script ne gere QUE l'import. Le template 422 et l'envoi sont geres
par TON automatisation Brevo (cote Brevo, pas ici).

Pourquoi vider la liste d'abord ? Une automatisation "quand un contact
entre dans la liste" ne se declenche qu'a l'ENTREE. Si le contact y est
deja, un nouvel import ne renvoie rien. On vide donc pour qu'il re-entre.

AUCUNE extraction GTS. Emails envoyes POUR DE VRAI
  -> uniquement les adresses de test (Soufiane + Laziz).

Lancement (quand TU decides de l'executer) :
  app\backend\.venv\Scripts\python.exe app\backend\test_brevo_complet.py
"""

import os
import pathlib
import time

import requests                 # pour envoyer les requetes HTTP a Brevo
from dotenv import load_dotenv   # pour lire le fichier .env

# --- Configuration ---
load_dotenv(pathlib.Path(__file__).resolve().parent / ".env")
API_KEY = os.getenv("BREVO_API_KEY")  # la cle Brevo (jamais en dur ici)
LISTE = 197          # ta liste de test (automatisation -> template 422)
ATTENTE = 60         # secondes d'attente apres le vidage (Brevo est asynchrone)

# En-tete commun a tous les appels Brevo.
EN_TETE = {"api-key": API_KEY, "content-type": "application/json"}

# --- Contacts locaux (toi + Laziz) — remplacent l'extraction GTS ---
CONTACTS = [
    {
        "nom": "BENMOUHOUB", "prenom": "Soufiane",
        "email": "sbenmouhoub@toureiffel.paris",
        "telephone": "0753291709", "creneau": "14h",
        "date_visite": "29/07/2026",
    },
    {
        "nom": "SEDDIKI", "prenom": "Laziz",
        "email": "slaziz@toureiffel.paris",
        "telephone": "0786453219", "creneau": "16h",
        "date_visite": "29/07/2026",
    },
]


# Met le telephone au format international attendu par Brevo (+33...).
def formater_telephone(tel):
    tel = tel.strip().replace(" ", "")
    if tel.startswith("+"):      # deja bon
        return tel
    if tel.startswith("0"):      # 0753... -> +33753...
        return "+33" + tel[1:]
    if tel.startswith("33"):     # 33751... -> +33751...
        return "+" + tel
    return tel


# Transforme le creneau "14h" en "14:00".
def formater_creneau(creneau):
    return creneau.replace("h", ":00").strip() if "h" in creneau else creneau


# Transforme la date "29/07/2026" en "2026-07-29" (format Brevo).
def formater_date(date_fr):
    j, m, a = date_fr.split("/")   # decoupe jour / mois / annee
    return f"{a}-{m}-{j}"


# Compte les contacts de la liste (pour voir l'etat avant/apres).
def compter_contacts_liste():
    reponse = requests.get(
        f"https://api.brevo.com/v3/contacts/lists/{LISTE}",
        headers=EN_TETE, timeout=15,
    )
    if reponse.status_code == 200:
        return reponse.json().get("totalSubscribers")
    return None


# Vide la liste : retire TOUS ses contacts.
# Necessaire pour que l'automatisation se re-declenche a la re-entree.
def vider_liste():
    reponse = requests.post(
        f"https://api.brevo.com/v3/contacts/lists/{LISTE}/contacts/remove",
        json={"all": True},          # "all" = tous les contacts de la liste
        headers=EN_TETE, timeout=30,
    )
    # Brevo repond 200/201 (traitement lance) ou 204 (ok sans contenu).
    ok = reponse.status_code in (200, 201, 204)
    return ok, f"HTTP {reponse.status_code} : {reponse.text[:200]}"


# Ajoute UN contact a la liste (il "entre" -> automatisation declenchee).
def importer_contact(contact):
    corps = {
        "email": contact["email"],           # l'email = l'identifiant du contact
        "attributes": {                       # les champs personnalises Brevo
            "NOM": contact["nom"],
            "PRENOM": contact["prenom"],
            "SMS": formater_telephone(contact["telephone"]),
            "DATE_VISITE": formater_date(contact["date_visite"]),
            "CRENEAU_HORAIRE": formater_creneau(contact["creneau"]),
        },
        "listIds": [LISTE],                  # dans quelle liste le ranger
        "updateEnabled": True,               # met a jour le contact s'il existe deja
    }
    reponse = requests.post(
        "https://api.brevo.com/v3/contacts",
        json=corps, headers=EN_TETE, timeout=15,
    )
    # 201 = cree, 204 = mis a jour.
    if reponse.status_code in (201, 204):
        return True, "ok"
    return False, f"HTTP {reponse.status_code} : {reponse.text[:200]}"


# Fonction principale : enchaine les 5 etapes du test complet.
def main():
    print("=" * 55)
    print("  TEST BREVO COMPLET — liste", LISTE)
    print("=" * 55)

    # Securite : on s'arrete si la cle API n'est pas la.
    if not API_KEY:
        print("ERREUR : BREVO_API_KEY absente du .env")
        return

    # Etape 1 : etat de depart
    avant = compter_contacts_liste()
    print(f"\n[1] Contacts dans la liste au depart : {avant}")

    # Etape 2 : vider la liste SEULEMENT s'il y a des contacts dedans.
    # (Brevo refuse de vider une liste deja vide -> erreur 400.)
    if avant and avant > 0:
        print("[2] Vidage de la liste...")
        ok, msg = vider_liste()
        print("    ->", "vide" if ok else f"ECHEC : {msg}")
        if not ok:
            return

        # Etape 3 : attendre que Brevo applique la suppression (asynchrone)
        print(f"[3] Attente de {ATTENTE}s (Brevo applique la suppression)...")
        time.sleep(ATTENTE)
    else:
        print("[2] Liste deja vide -> pas de vidage, pas d'attente.")

    # Etape 4 : importer les contacts (ils "entrent" -> automatisation)
    print(f"[4] Import de {len(CONTACTS)} contact(s)...")
    reussis = 0
    for c in CONTACTS:
        ok, msg = importer_contact(c)
        if ok:
            reussis += 1
            print(f"    OK    {c['nom']} {c['prenom']}")
        else:
            print(f"    ECHEC {c['nom']} : {msg}")

    # Etape 5 : bilan + rappel de verifier la boite mail
    apres = compter_contacts_liste()
    print(f"\n[5] {reussis}/{len(CONTACTS)} importes. Liste = {apres} contact(s).")
    print("\n-> Verifie ta boite mail : tu dois recevoir le template 422.")
    print("-> Si rien n'arrive : verifie que l'automatisation Brevo sur la")
    print("   liste", LISTE, "autorise un contact a re-entrer plusieurs fois.")


if __name__ == "__main__":
    main()