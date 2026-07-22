import os
import requests
import urllib.parse
from datetime import datetime, timedelta
import pyodbc
from dotenv import load_dotenv


# Chargement des variables d'environnement depuis le fichier .env du dossier courant
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

now = datetime.now().strftime("%Y-%m-%d")


def request_brevo(tag,date_now):

    campagne = urllib.parse.quote(tag)


    url = f"https://api.brevo.com/v3/smtp/statistics/aggregatedReport?startDate={date_now}&endDate={date_now}&tag={campagne}"

    headers = {
        "accept": "application/json",
        "api-key": os.getenv("BREVO_API_KEY")
    }

    response = requests.get(url, headers=headers)
    if(len (response.json()) > 0) :
        return response.json()["requests"]
    
def update_bi(tag,date,nbr_contact):
    # Configuration de la connexion
    server_name = os.getenv("BI_SQL_SERVER")
    database_name = os.getenv("BI_SQL_DATABASE")
    username = os.getenv("BI_SQL_UID")
    password = os.getenv("BI_SQL_PWD")

    connection_bi_sete_dev = pyodbc.connect(
        'Driver={SQL Server};'
        'Server=' + server_name + ';'
        'Database=' + database_name + ';'
        'UID=' + username + ';'
        'PWD=' + password
    )
    # Requête d'update
    update_query = f"""
    update BRV_FIABILITE_TRANSACTIONNEL 
        set NB_EMAILS_ENVOYES = {nbr_contact} 
        where DATE_ENVOI = '{date}' 
        and NOM_CAMPAGNE = '{tag}'
    """
    print(update_query)
    cursor_dev = connection_bi_sete_dev.cursor()
    cursor_dev.execute(update_query)
    connection_bi_sete_dev.commit()  # Confirmer la transaction
    connection_bi_sete_dev.close()


# Tags des campagnes
campaign_tags = [
    "Campagne_préparation_visite_guidée_FR",
    "Campagne_préparation_visite_guidée_EN",
    "Campagne_préparation_générique_FR_EN",
    "Campagne_remerciements_visite_guidée_FR",
    "Campagne_remerciements_visite_guidée_EN",
    "Campagne_remerciements_générique_FR_EN",
    "Campagne_préparation_brunch_FR_EN_2d etage",
    "Campagne_remerciements_brunch_FR_EN",
    "Campagne_préparation_brunch_FR_EN"

]

for tag in campaign_tags:
    delivre = request_brevo(tag,now)
 
    update_bi(tag,now,delivre)

