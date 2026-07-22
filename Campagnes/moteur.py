import os
import time
from datetime import date

from lib_principale import *
from lib_log import *
from campagnes import CAMPAGNES 

from requete_preparation import construire_requete_preparation
from requete_preparation_temp import construire_requete_preparation_temp
from requete_remerciment import construire_requete_remerciment
from requete_remerciment_temp import construire_requete_remerciment_temp

# Clé API Brevo
api_key = os.getenv("BREVO_API_KEY")

for campagne in CAMPAGNES:
    nom = campagne["nom"]
    id_list = campagne["id_list"]
    generic = campagne["generic"]
    on_off = campagne["on_off"]
    tag = campagne["tag"]

    log_info(f"Début de la campagne {nom}")

    if not ON_OFF_VG(on_off):
        continue

    # Choix des requêtes selon le type de campagne
    if campagne["type"] == "preparation":
        requete = construire_requete_preparation(campagne)
        requete_temp = construire_requete_preparation_temp(campagne)

    else:
        requete = construire_requete_remerciment(campagne)
        requete_temp = construire_requete_remerciment_temp(campagne)

    # Vérifie si la liste Brevo contient déjà des contacts
    if info_list(id_list, api_key) > 0:
        log_info(f"Suppression des contacts de la liste {id_list}")

        remove_all(id_list, api_key)

        # On laisse le temps à Brevo de supprimer les contacts
        time.sleep(60)

    # Exécution de la requête SQL et récupération des contacts
    reponse_import = import_contacts(requete, requete_temp, generic)

    # Contacts à envoyer à Brevo
    body = reponse_import[0]

    # Nombre de contacts récupérés
    nbr_contacts = reponse_import[1]

    aujourdhui = date.today().strftime("%Y-%m-%d")

    # Vérifie qu'il y a des contacts à importer
    if nbr_contacts > 1:
        time.sleep(60)

        Import_Contacts_Brevo(body, id_list, api_key, generic)

        cnx_bi(tag, aujourdhui, nbr_contacts)

        log_info(f"Campagne {nom} terminée avec succès.")

log_info("Fin de toutes les campagnes.\n")