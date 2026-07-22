# Brevo — Campagnes & Fiabilité

Scripts Python pour la gestion des campagnes e-mail Brevo (import/suppression de
contacts) et le suivi de fiabilité (statistiques d'envoi remontées vers la BI).

## Structure

| Dossier        | Rôle                                                                 |
| -------------- | -------------------------------------------------------------------- |
| `Campagnes/`   | Scripts d'import des contacts dans les listes Brevo, par campagne.    |
| `Fiabiité/`    | Remontée des statistiques d'envoi Brevo vers la base BI.             |

Chaque dossier est autonome : il possède son propre fichier `.env`, son
`.env.example` et son `requirements.txt`.

## Configuration

Les secrets (clé API Brevo, identifiants SQL Server) ne sont **pas** versionnés.
Ils sont lus depuis un fichier `.env` local, ignoré par Git.

Pour chaque dossier (`Campagnes/` et `Fiabiité/`) :

```bash
cp .env.example .env
# puis éditer .env avec les vraies valeurs
```

Variables utilisées :

| Variable          | Description                                   |
| ----------------- | --------------------------------------------- |
| `BREVO_API_KEY`   | Clé API Brevo (`xkeysib-…`).                  |
| `BI_SQL_SERVER`   | Serveur SQL de la BI.                         |
| `BI_SQL_DATABASE` | Base de données de la BI.                     |
| `BI_SQL_UID`      | Utilisateur SQL de la BI.                     |
| `BI_SQL_PWD`      | Mot de passe SQL de la BI.                    |
| `GTS_SQL_SERVER`  | Serveur SQL GTSVISION (dossier Campagnes).    |
| `GTS_SQL_DATABASE`| Base de données GTSVISION.                    |
| `GTS_SQL_UID`     | Utilisateur SQL GTSVISION.                    |
| `GTS_SQL_PWD`     | Mot de passe SQL GTSVISION.                   |

## Installation

```bash
cd Campagnes        # ou cd Fiabiité
python -m venv .venv
.venv\Scripts\activate      # Windows
pip install -r requirements.txt
```

## Exécution

Lancer un script depuis son dossier (pour que le `.env` local soit chargé) :

```bash
cd Campagnes
python Preparation_VG_FR.py
```
