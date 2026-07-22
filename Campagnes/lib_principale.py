import os
import time
import requests
import sib_api_v3_sdk
from sib_api_v3_sdk.rest import ApiException
from datetime import date,timedelta
import pyodbc
from dotenv import load_dotenv
from lib_log import setup_logging, log_info, log_error


# Chargement des variables d'environnement depuis le fichier .env du dossier courant
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

setup_logging()

# Fonction pour statut preparation
def ON_OFF_VG(indicator:str):
    # Paramètres de connexion
    server = os.getenv("BI_SQL_SERVER")
    database = os.getenv("BI_SQL_DATABASE")
    username = os.getenv("BI_SQL_UID")
    password = os.getenv("BI_SQL_PWD")
    # Chaîne de connexion
    conn_str = f"DRIVER={{SQL Server}};SERVER={server};DATABASE={database};UID={username};PWD={password}"

    # Connexion à la base de données
    try:
        conn = pyodbc.connect(conn_str)
        log_info(f"Connexion avec succès à la base de donnée {database}.")
    except pyodbc.Error as ex:
        log_error(f"Erreur de connexion à la base de donnée {database}.", ex)
        log_info("Traitement terminé suite à une erreur")
        print("Traitement terminé avec des erreurs.")
        exit()

    # Création d'un curseur pour exécuter la requête
    cursor = conn.cursor()

    if indicator.lower() == "p":
        colonne = "preparation_VG_actif"
    elif indicator.lower() == "r":
        colonne = "remerciement_VG_actif"
    elif indicator.lower() == "pg":
        colonne = "preparation_generique_actif"
    elif indicator.lower() == "rg":
        colonne = "remerciement_generique_actif"
    else:
        print("Indicateur incorrect")
        exit()
    # Requête SQL
    sql_query = f'SELECT {colonne} FROM INTERFACE_ON_OFF'

    try:
        # Exécution de la requête
        cursor.execute(sql_query)
        log_info("Requête exécuté avec succès.")

        # Récupération des résultats
        try:
            results = cursor.fetchall()
            log_info(f"Récupération de donnée dans \"{colonne}\" avec succès.")

            # Affichage des résultats
            for row in results:
                #print(row.preparation_VG_actif)
                print("Traitement en cours...")
                if indicator.lower() == "p":
                    ON_OFF_preparation = row.preparation_VG_actif
                elif indicator.lower() == "r":
                    ON_OFF_preparation = row.remerciement_VG_actif
                elif indicator.lower() == "pg":
                    ON_OFF_preparation = row.preparation_generique_actif
                elif indicator.lower() == "rg":
                    ON_OFF_preparation = row.remerciement_generique_actif
                break
        except pyodbc.Error as fetch_error:
            log_error(f"Erreur lors de la récupération de donnée dans \"{colonne}\":", fetch_error)
            ON_OFF_preparation = None
        
    except pyodbc.Error as e:
        # Gestion des erreurs
        log_error("Erreur lors de l'exécution de la requête :",e)
        ON_OFF_preparation = None
    
    finally:
        # Fermeture de la connexion et du curseur
        cursor.close()
        conn.close()

    return ON_OFF_preparation


# Fonction d'export de sql_server
def import_contacts(query,query_temp,is_generic=False):
    # se connecter à la base de données
    gts_server = os.getenv("GTS_SQL_SERVER")
    gts_database = os.getenv("GTS_SQL_DATABASE")
    gts_username = os.getenv("GTS_SQL_UID")
    gts_password = os.getenv("GTS_SQL_PWD")
    conn_str = f"DRIVER={{SQL Server}};SERVER={gts_server};DATABASE={gts_database};UID={gts_username};PWD={gts_password}"
    try:
        conn = pyodbc.connect(conn_str)
        log_info(f"Connexion avec succès à la base de donnée GTSVISION_PROD.")
    except pyodbc.Error as ex:
        log_error("Erreur de connexion à la base de donnée GTSVISION_PROD",ex)
        log_info("Traitement terminé suite à une erreur")
        print("Traitement terminé avec des erreurs.")
        exit()

    # création du cursor pour executer les requetes
    cursor = conn.cursor()

    # Exécution de la première partie de la requête pour créer la table temp
    cursor.execute(query_temp)
    conn.commit()    

    

    # récupération du résultat de la requête
    try:
        cursor.execute(query)
        log_info("Requête exécuté avec succès.")
        result = cursor.fetchall()
        try:
            log_info(f"Date de visite: {result[0][0]}")
            log_info(f"Nombre de contacts récupéré dépuis GTS: {len(result)}")
        except IndexError:
            log_info("Pas de contact disponible.")
        finally:
             # Fermeture de la connexion
            conn.close()
            if not is_generic and result:
                log_info(f"Langue: {result[0][2]}")
                langue = result[0][2]
    except pyodbc.Error as query_error:
        log_error("Erreur lors de l'exécution de la requête.",query_error)
    

    #initialisation des variables
    nbr_contacts = 0
    body = ""
    aujourd_hui = date.today() + timedelta(days=1)
    date_formattee = aujourd_hui.strftime("%Y-%m-%d")
    # Nettoyage et aggrégation du résultat et ensuite on l'affiche
    for row in result:
        for r in row:
            body = body + str(r)+";" #rajout du champs + ;
        body = body + "\n" # rajout du saut de ligne
        nbr_contacts = nbr_contacts + 1 # Compteur de contacts
    # Si c'est une campagne générique on aura pas besoin de l'attribut Langue
    """if is_generic == True and nbr_contacts > 0:
        # Rajout des contacts interne en plus qui vont recevoir le mail
        body = body + str(date_formattee) + ";09:30;Othmane;Ouadghiri;oouadghiri@toureiffel.paris;+33666666661;" + "\n"
        # body = body + str(date_formattee)+";09:30;Stephanie;Renault;srenault@toureiffel.paris;+33666666662;"+ "\n"
        # body = body + str(date_formattee) + ";09:30;Thomas;Ciano;tciano@toureiffel.paris;+33666666665;" + "\n"
        # body = body + str(date_formattee) + ";09:30;Nathalie;Bruel;nbruel@toureiffel.paris;+33666666666;" + "\n"
        body = body + str(date_formattee) + ";09:30;Rabah;Amrouche;ramrouche@toureiffel.paris;+33666666663;"
    elif is_generic == False and nbr_contacts > 0 :
        # Rajout des contacts interne en plus qui vont recevoir le mail
        body = body + str(date_formattee)+";09:30;" + langue + ";Othmane;Ouadghiri;oouadghiri@toureiffel.paris;"+ "\n"
        #body = body + str(date_formattee)+";09:30;English;Stephanie;Renault;srenault@toureiffel.paris;"+ "\n"
        #body = body + str(date_formattee) + ";09:30;English;Thomas;Ciano;tciano@toureiffel.paris;" + "\n"
        #body = body + str(date_formattee) + ";09:30;English;Nathalie;Bruel;nbruel@toureiffel.paris;" + "\n"
        body = body + str(date_formattee)+";09:30;" + langue + ";Rabah;Amrouche;ramrouche@toureiffel.paris;"#+ "\n"
        #body = body + str(date_formattee)+";09:30;English;Clementine;Baju;cbaju@toureiffel.paris;"
    """
    return body,nbr_contacts

def remove_all(id_list,api_key):

    url = "https://api.brevo.com/v3/contacts/lists/"+ str(id_list) +"/contacts/remove"

    payload = {"all": True}
    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "api-key": api_key,
    }

    try:
        response = requests.post(url, json=payload, headers=headers)

        # Raise error if request not succesfull
        response.raise_for_status()

        log_info("Contacts supprimés avec succès.")
    except requests.exceptions.HTTPError as http_err:
        log_error("Une erreur HTTP est survenue",http_err)
    except requests.exceptions.RequestException as req_err:
        log_error("Erreur lors de l'exécution de la requête de suppression des contacts.", req_err)

def info_list(id_list,api_key):
    url = "https://api.brevo.com/v3/contacts/lists/"+ str(id_list) + "/contacts?limit=50&offset=0&sort=desc"

    headers = {
        "accept": "application/json",
        "api-key": api_key
    }
    response = requests.get(url, headers=headers)
    return response.json()['count']

# Fonction d'import de contact dans brevo
def Import_Contacts_Brevo(body, id,api_key,is_generic):

    try:
        # Initialisation de la configuration de l'API
        configuration = sib_api_v3_sdk.Configuration()
        configuration.api_key['api-key'] = api_key

        # Initialisation de l'objet API pour gérer les contacts
        api_instance = sib_api_v3_sdk.ContactsApi(sib_api_v3_sdk.ApiClient(configuration))

        # Configuration de la demande d'importation de contacts
        request_contact_import = sib_api_v3_sdk.RequestContactImport()
        if is_generic == True:
            request_contact_import.file_body = "DATE_VISITE;NOM;PRENOM;EMAIL\n" + body
        elif is_generic == False:
            request_contact_import.file_body = "DATE_VISITE;CRENEAU_HORAIRE;LANGUE_CHOISIE;NOM;PRENOM;EMAIL\n" + body
        request_contact_import.list_ids = [id]  # Identifiant de la liste de contacts créée précédemment
        request_contact_import.email_blacklist = False
        request_contact_import.sms_blacklist = False
        request_contact_import.update_existing_contacts = True
        request_contact_import.empty_contacts_attributes = False

        # call the API to import contacts into the list
        api_response = api_instance.import_contacts(request_contact_import)
        log_info(f"Import des contacts par API.")

    except ApiException as e:
        log_error("Error lors de l'appel API ContactsApi->import_contacts:", e)
        
    except Exception as general_err:
        log_error("Une erreur est survenue lors l'import des contact", general_err)


def cnx_bi(tag,date,nbr_contact):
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

    # Requête d'insertion
    insert_query = f"""
    INSERT INTO BRV_FIABILITE_TRANSACTIONNEL (DATE_ENVOI, NOM_CAMPAGNE, NB_CONTACTS_CHARGES, NB_EMAILS_ENVOYES, NB_CONTACTS_GTS)
    VALUES ('{date}', '{tag}', 0, 0, {nbr_contact})
    """
    #print(insert_query)

    cursor_dev = connection_bi_sete_dev.cursor()
    cursor_dev.execute(insert_query)
    connection_bi_sete_dev.commit()  # Confirmer la transaction
    connection_bi_sete_dev.close()