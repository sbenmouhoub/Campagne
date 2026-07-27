"""Routes de l'API."""

from fastapi import APIRouter

from app.api import campagnes, referentiels

# Routeur principal : toutes les routes sont préfixées par /api/v1
routeur_api = APIRouter(prefix="/api/v1")
routeur_api.include_router(campagnes.routeur)
routeur_api.include_router(referentiels.routeur)

__all__ = ["routeur_api"]
