r"""
test_soudure_local.py — teste la SOUDURE (transformation + import), SANS GTS.

Idee : on SIMULE le resultat de l'extraction GTS (2 contacts au format
des 7 colonnes que GTS renvoie), on les TRANSFORME au format Brevo, puis
on les IMPORTE dans la liste 197.

C'est EXACTEMENT ce que fera moteur.py, mais sans connecter GTS :
les lignes sont fournies en local au lieu de venir de la base.

  [simulation]     2 lignes au format GTS
        v
  [SOUDURE]        format GTS  ->  format Brevo   (le vrai morceau teste ici)
        v
  [import]         charger dans la liste 197      (deja prouve)

AUCUNE base GTS. Emails reels -> uniquement les 2 adresses de test.

Lancement :
  app\backend\.venv\Scripts\python.exe app\backend\test_soudure_local.py
"""

import os
import pathlib
import time

import requests
from dotenv import load_dotenv

# --- Configuration ---
load_dotenv(pathlib.Path(__file__).resolve().parent / ".env")
API_KEY = os.getenv("BREVO_API_KEY")
LISTE = 197          # ta liste de test (automatisation -> template 422)
ATTENTE = 60         # secondes d'attente apres un vidage (Brevo est asynchrone)

EN_TETE = {"api-key": API_KEY, "content-type": "application/json"}

# L'ordre EXACT des 7 colonnes renvoyees par l'extraction GTS.
COLONNES_GTS = [
    "Date_visite", "creneau_horaire", "Langue",
    "Nom", "Prenom", "Email", "Telephone_mobile",
]

# 2 contacts AU FORMAT LIGNE GTS (comme si l'extraction les avait sortis).
# Meme ordre que COLONNES_GTS. Donnees deja "propres", comme GTS les renvoie
# (date ISO, creneau HH:MM, telephone deja en +33).
LIGNES_GTS = [
    ["2026-07-30", "14:00", "Français", "BENMOUHOUB", "Soufiane",
     "sbenmouhoub@toureiffel.paris", "+33753291709"],
    ["2026-07-30", "16:00", "Français", "SEDDIKI", "Laziz",
     "slaziz@toureiffel.paris", "+33786453219"],
]


# =====================================================================
#  LA SOUDURE : transforme UNE ligne GTS (7 colonnes) en contact Brevo.
#  C'est le coeur de ce test — et de moteur.py plus tard.
# =====================================================================
def ligne_gts_vers_brevo(ligne):
    # On associe chaque valeur a son nom de colonne (plus lisible que ligne[0]).
    donnees = dict(zip(COLONNES_GTS, ligne))
    # On range les infos GTS dans les champs attendus par Brevo.
    return {
        "email": donnees["Email"],
        "attributes": {
            "NOM": donnees["Nom"],
            "PRENOM": donnees["Prenom"],
            "SMS": donnees["Telephone_mobile"],
            "DATE_VISITE": donnees["Date_visite"],
            "CRENEAU_HORAIRE": donnees["creneau_horaire"],
            # Langue : info interne GTS, pas envoyee a Brevo ici.
        },
        "listIds": [LISTE],
        "updateEnabled": True,
    }


# Compte les contacts de la liste (etat avant/apres).
def compter_contacts_liste():
    reponse = requests.get(
        f"https://api.brevo.com/v3/contacts/lists/{LISTE}",
        headers=EN_TETE, timeout=15,
    )
    if reponse.status_code == 200:
        return reponse.json().get("totalSubscribers")
    return None


# Vide la liste : retire TOUS ses contacts (re-declenche l'automatisation).
def vider_liste():
    reponse = requests.post(
        f"https://api.brevo.com/v3/contacts/lists/{LISTE}/contacts/remove",
        json={"all": True},
        headers=EN_TETE, timeout=30,
    )
    ok = reponse.status_code in (200, 201, 204)
    return ok, f"HTTP {reponse.status_code} : {reponse.text[:200]}"


# Envoie UN contact deja au format Brevo (le corps est deja pret).
def importer_corps(corps):
    reponse = requests.post(
        "https://api.brevo.com/v3/contacts",
        json=corps, headers=EN_TETE, timeout=15,
    )
    if reponse.status_code in (201, 204):   # 201 cree, 204 mis a jour
        return True, "ok"
    return False, f"HTTP {reponse.status_code} : {reponse.text[:200]}"


# Fonction principale : simulation -> soudure -> import.
def main():
    print("=" * 55)
    print("  TEST SOUDURE LOCALE (sans GTS) — liste", LISTE)
    print("=" * 55)

    if not API_KEY:
        print("ERREUR : BREVO_API_KEY absente du .env")
        return

    # Etape 1 : etat de depart
    avant = compter_contacts_liste()
    print(f"\n[1] Contacts dans la liste au depart : {avant}")

    # Etape 2 : vider SEULEMENT s'il y a des contacts (sinon Brevo renvoie 400)
    if avant and avant > 0:
        print("[2] Vidage de la liste...")
        ok, msg = vider_liste()
        print("    ->", "vide" if ok else f"ECHEC : {msg}")
        if not ok:
            return
        print(f"[3] Attente de {ATTENTE}s (Brevo applique la suppression)...")
        time.sleep(ATTENTE)
    else:
        print("[2] Liste deja vide -> pas de vidage, pas d'attente.")

    # Etape 4 : SOUDURE + import (chaque ligne GTS -> contact Brevo -> import)
    print(f"[4] Soudure + import de {len(LIGNES_GTS)} ligne(s) GTS...")
    reussis = 0
    for ligne in LIGNES_GTS:
        corps = ligne_gts_vers_brevo(ligne)   # <- la transformation
        ok, msg = importer_corps(corps)
        if ok:
            reussis += 1
            print(f"    OK    {corps['attributes']['NOM']} {corps['attributes']['PRENOM']}")
        else:
            print(f"    ECHEC {corps['email']} : {msg}")

    # Etape 5 : bilan
    apres = compter_contacts_liste()
    print(f"\n[5] {reussis}/{len(LIGNES_GTS)} importes. Liste = {apres} contact(s).")
    print("\n-> Verifie ta boite mail : tu dois recevoir le template 422.")


if __name__ == "__main__":
    main()
