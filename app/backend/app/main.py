"""
Point d'entrée de l'API.

Démarrage :
    .venv\\Scripts\\uvicorn.exe app.main:app --reload

Puis dans le navigateur :
    http://localhost:8000/docs     documentation interactive
    http://localhost:8000/sante    état du serveur
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api import routeur_api
from app.core.config import parametres
from app.core.database import verifier_connexion

# Les modèles doivent être importés pour que SQLAlchemy résolve
# les relations entre eux avant la première requête.
import app.models  # noqa: F401


@asynccontextmanager
async def cycle_de_vie(app: FastAPI):
    """Exécuté au démarrage, puis à l'arrêt du serveur.

    On vérifie la connexion MySQL immédiatement : mieux vaut un refus
    de démarrer avec un message clair qu'une erreur à la première
    requête d'un utilisateur.
    """
    print()
    print("  Demarrage de l'API")
    print(f"  Environnement : {parametres.environnement}")

    try:
        infos = verifier_connexion()
        print(f"  MySQL {infos['version']} — base '{infos['base']}' — "
              f"{infos['tables']} tables")
    except Exception as err:
        print(f"  ECHEC de connexion a MySQL : {err}")
        raise

    print(f"  Documentation : http://localhost:8000/docs")
    print()

    yield

    print("\n  Arret de l'API\n")


app = FastAPI(
    title="Campagnes Brevo — API",
    description=(
        "Gestion des campagnes emailing Brevo.\n\n"
        "Remplace les scripts Python par une configuration en base de "
        "données, pilotable depuis une interface web."
    ),
    version=__version__,
    lifespan=cycle_de_vie,
    # La documentation est désactivée en production
    docs_url=None if parametres.est_production else "/docs",
    redoc_url=None if parametres.est_production else "/redoc",
)


# ---------------------------------------------------------------------
#  CORS
#
#  Le navigateur interdit par défaut à une page servie par
#  localhost:5173 (React) d'appeler localhost:8000 (l'API).
#  On autorise explicitement les origines listées dans le .env.
# ---------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=parametres.liste_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(routeur_api)


@app.get("/sante", tags=["Système"], summary="État du serveur")
def sante() -> dict:
    """Vérifie que l'API et la base répondent.

    Utile pour la supervision et pour diagnostiquer rapidement une
    panne : si cette route échoue, le problème vient de la base.
    """
    try:
        infos = verifier_connexion()
        return {
            "statut": "ok",
            "version": __version__,
            "environnement": parametres.environnement,
            "base_de_donnees": infos,
        }
    except Exception as err:
        return {
            "statut": "erreur",
            "version": __version__,
            "detail": str(err),
        }


@app.get("/", include_in_schema=False)
def racine() -> dict:
    return {
        "application": "Campagnes Brevo",
        "version": __version__,
        "documentation": "/docs",
    }
