r"""
test_brevo.py — test LOCAL de l'import Brevo, SANS GTS.

But : vérifier que le formatage des contacts + l'import dans Brevo
fonctionnent, en utilisant des contacts locaux (pas d'extraction GTS).

Ce que fait ce script :
  1. formate 2 contacts locaux
  2. se connecte à Brevo (clé du .env)
  3. les AJOUTE dans la liste de test (option A : sans vider)
  4. affiche le résultat + le nombre de contacts de la liste

Lancement :
  app\backend\.venv\Scripts\python.exe app\backend\test_brevo.py
"""

import os
import pathlib

import requests              # pour envoyer les requêtes HTTP à Brevo
from dotenv import load_dotenv  # pour lire le fichier .env

# --- Configuration ---
# On charge le .env pour récupérer la clé API Brevo.
load_dotenv(pathlib.Path(__file__).resolve().parent / ".env")
API_KEY = os.getenv("BREVO_API_KEY")  # la clé Brevo (jamais écrite en dur ici)
LISTE_TEST = 52  # l'id de la liste Brevo de test

# --- Les contacts locaux (remplacent l'extraction GTS) ---
# Format brut, tel que donné. Le script les met au format Brevo.
CONTACTS = [
    {
        "nom": "BENMOUHOUB",
        "prenom": "Soufiane",
        "email": "sbenmouhoub@toureiffel.paris",
        "telephone": "0753291709",
        "creneau": "14h",
        "date_visite": "29/07/2026",
    },
    {
        "nom": "SEDDIKI",
        "prenom": "Laziz",
        "email": "slaziz@toureiffel.paris",
        "telephone": "0786453219",
        "creneau": "16h",
        "date_visite": "29/07/2026",
    },
]


# Met le téléphone au format international attendu par Brevo (+33...).
def formater_telephone(tel: str) -> str:
    tel = tel.strip().replace(" ", "")
    if tel.startswith("+"):      # déjà bon
        return tel
    if tel.startswith("0"):      # 0753... -> +33753...
        return "+33" + tel[1:]
    if tel.startswith("33"):     # 33751... -> +33751...
        return "+" + tel
    return tel


# Transforme le créneau "14h" en "14:00".
def formater_creneau(creneau: str) -> str:
    return creneau.replace("h", ":00").strip() if "h" in creneau else creneau


# Transforme la date "29/07/2026" en "2026-07-29" (format Brevo).
def formater_date(date_fr: str) -> str:
    j, m, a = date_fr.split("/")   # découpe jour / mois / année
    return f"{a}-{m}-{j}"


# Envoie UN contact à Brevo et l'ajoute à la liste de test.
def importer_contact(contact: dict) -> tuple[bool, str]:
    # On prépare les données du contact au format attendu par Brevo.
    corps = {
        "email": contact["email"],           # l'email = l'identifiant du contact
        "attributes": {                       # les champs personnalisés Brevo
            "NOM": contact["nom"],
            "PRENOM": contact["prenom"],
            "SMS": formater_telephone(contact["telephone"]),
            "DATE_VISITE": formater_date(contact["date_visite"]),
            "CRENEAU_HORAIRE": formater_creneau(contact["creneau"]),
        },
        "listIds": [LISTE_TEST],             # dans quelle liste le ranger
        "updateEnabled": True,               # si le contact existe déjà, on le met à jour
    }
    # On envoie la requête à Brevo (POST = créer/mettre à jour).
    reponse = requests.post(
        "https://api.brevo.com/v3/contacts",
        json=corps,
        headers={"api-key": API_KEY, "content-type": "application/json"},
        timeout=15,
    )
    # Brevo répond 201 (créé) ou 204 (mis à jour) si tout va bien.
    if reponse.status_code in (201, 204):
        return True, "ok"
    # Sinon, on renvoie le code et le message d'erreur.
    return False, f"HTTP {reponse.status_code} : {reponse.text[:200]}"


# Demande à Brevo combien de contacts contient la liste de test.
def nombre_contacts_liste() -> int | None:
    reponse = requests.get(
        f"https://api.brevo.com/v3/contacts/lists/{LISTE_TEST}",
        headers={"api-key": API_KEY},
        timeout=15,
    )
    if reponse.status_code == 200:
        return reponse.json().get("totalSubscribers")
    return None


# Fonction principale : orchestre tout le test.
def main():
    print("=" * 55)
    print("  TEST IMPORT BREVO — liste de test", LISTE_TEST)
    print("=" * 55)

    # Sécurité : on s'arrête si la clé API n'est pas là.
    if not API_KEY:
        print("ERREUR : BREVO_API_KEY absente du .env")
        return

    # On affiche les contacts qu'on va importer.
    print(f"\nContacts à importer : {len(CONTACTS)}")
    for c in CONTACTS:
        tel = formater_telephone(c["telephone"])
        print(f"  • {c['nom']} {c['prenom']:10} {c['email']:32} {tel}")

    # On importe chaque contact, un par un.
    print("\nImport en cours...")
    reussis = 0
    for c in CONTACTS:
        ok, message = importer_contact(c)
        if ok:
            reussis += 1
            print(f"  ✓ {c['nom']} {c['prenom']} importé")
        else:
            print(f"  ✗ {c['nom']} {c['prenom']} ÉCHEC : {message}")

    # On affiche le bilan + le nombre total de contacts de la liste.
    total = nombre_contacts_liste()
    print(f"\n{reussis}/{len(CONTACTS)} contacts importés.")
    if total is not None:
        print(f"La liste {LISTE_TEST} contient maintenant {total} contact(s).")
    print("\n→ Vérifie dans Brevo : Contacts > Listes > liste", LISTE_TEST)


if __name__ == "__main__":
    main()