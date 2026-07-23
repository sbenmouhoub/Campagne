"""Routes de l'API."""

from fastapi import APIRouter

from app.api import campagnes

# Routeur principal : toutes les routes sont préfixées par /api/v1
routeur_api = APIRouter(prefix="/api/v1")
routeur_api.include_router(campagnes.routeur)

__all__ = ["routeur_api"]
