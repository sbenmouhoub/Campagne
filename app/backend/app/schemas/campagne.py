"""
Schémas des campagnes — ce que l'API renvoie réellement.

Pourquoi ne pas renvoyer directement les modèles ?

  Un modèle contient TOUT : sql_personnalise, created_by,
  template_sql_id, updated_at... Renvoyer l'objet tel quel
  exposerait ces informations, et surtout : ajouter demain une
  colonne sensible au modèle la publierait automatiquement.

  Le schéma déclare explicitement ce qui sort. Rien d'autre ne
  peut fuiter, même par accident.

Second rôle : c'est lui qui produit la documentation automatique
de /docs. Chaque champ décrit ici apparaît dans la page de test.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SchemaBase(BaseModel):
    """Permet à Pydantic de lire un objet SQLAlchemy (et pas seulement
    un dictionnaire)."""

    model_config = ConfigDict(from_attributes=True)


# =====================================================================
#  RÉSUMÉS — versions allégées, imbriquées dans une campagne.
#  Quand une campagne renvoie son type/sa langue, on n'envoie que
#  l'essentiel, pas toute la table.
# =====================================================================
class LangueResume(SchemaBase):
    id: int
    code: str = Field(description="Code à 2 lettres : FR, EN, ES")
    libelle_affichage: str


class ProduitResume(SchemaBase):
    id: int
    gts_produit_id: int = Field(description="Identifiant du produit parent dans GTS")
    libelle: str


class GroupeProduitResume(SchemaBase):
    id: int
    nom: str


class TypeCampagneResume(SchemaBase):
    id: int
    code: str
    libelle: str
    couleur: str | None = None


class ListeBrevoResume(SchemaBase):
    id: int
    list_id_brevo: int = Field(description="Identifiant de la liste chez Brevo")
    nom: str


# =====================================================================
#  CAMPAGNE — vue LISTE (légère).
#  C'est ce que le tableau de l'interface affiche. Inutile d'envoyer
#  tout le détail pour dessiner une simple ligne de tableau.
# =====================================================================
class CampagneListe(SchemaBase):
    id: int
    code: str
    nom: str
    description: str | None = None

    type: TypeCampagneResume
    liste_brevo: ListeBrevoResume
    langue: LangueResume | None = None

    decalage_jours: int = Field(description="Signé : +1 préparation, -2 remerciement")
    sens_decalage: str = Field(description="Vu du client : J+1 ou J-2")
    mode_produits: str
    nb_produits: int = Field(description="Produits concernés, groupe compris")

    exiger_passage: bool
    exiger_seance: bool

    actif: bool = Field(description="Le ON/OFF de la campagne")
    ordre_execution: int
    derniere_validation: datetime | None = None
    updated_at: datetime

# =====================================================================
#  CAMPAGNE — vue DÉTAIL (complète).
#  Hérite de CampagneListe (« = liste + champs en plus ») et ajoute le
#  ciblage complet. Toujours PAS de sql_personnalise : réservé à une
#  route dédiée, pour le seul rôle administrateur.
# =====================================================================
class CampagneDetail(CampagneListe):
    groupe_produit: GroupeProduitResume | None = None
    produits: list[ProduitResume] = Field(
        default_factory=list,
        description="Produits ciblés individuellement, hors groupe",
    )
    produits_effectifs: list[ProduitResume] = Field(
        default_factory=list,
        description="Tous les produits concernés : groupe + individuels",
    )

    vider_liste_avant: bool
    seuil_min_contacts: int
    contacts_test_actifs: bool

    tag_bi: str
    tag_brevo: str | None = None
    planification_id: int | None = None

    created_at: datetime

# =====================================================================
#  SCHÉMA D'ENTRÉE — ce que l'API ACCEPTE (et non ce qu'elle renvoie).
#  Pydantic vérifie AUTOMATIQUEMENT le contenu envoyé par le navigateur
#  avant que le code métier ne s'exécute :
#    actif = "peut-etre"   -> refusé (pas un booléen)
#    motif de 300 car.     -> refusé (max 255)
# =====================================================================
class CampagneActivation(BaseModel):
    """Corps de la requête PATCH /campagnes/{id}/activer."""

    actif: bool = Field(description="Nouvel état de la campagne")
    motif: str | None = Field(
        default=None,
        max_length=255,
        description="Raison du changement, enregistrée dans l'historique",
    )

    @field_validator("motif")
    @classmethod
    def nettoyer_motif(cls, valeur: str | None) -> str | None:
        """Un motif composé uniquement d'espaces équivaut à pas de motif."""
        if valeur is None:
            return None
        valeur = valeur.strip()
        return valeur or None


# =====================================================================
#  SCHÉMA D'ENTRÉE — modification des champs SIMPLES d'une campagne.
#  Corps de la requête PUT /campagnes/{id}.
#
#  Tous les champs sont OPTIONNELS : on n'envoie que ce qui change.
#  Un champ absent = « ne pas toucher ». Un champ présent = « remplace ».
#
#  Pydantic vérifie chaque valeur AVANT le code métier :
#    nom vide            -> refusé (min 1 caractère)
#    seuil négatif       -> refusé (>= 0)
#    texte trop long     -> refusé (max_length)
# =====================================================================
class CampagneModification(BaseModel):
    nom: str | None = Field(
        default=None, min_length=1, max_length=120,
        description="Nouveau nom affiché de la campagne",
    )
    description: str | None = Field(
        default=None, max_length=2000,
        description="Description libre (peut être vidée)",
    )
    tag_bi: str | None = Field(
        default=None, min_length=1, max_length=120,
        description="Tag utilisé pour le suivi statistique",
    )
    seuil_min_contacts: int | None = Field(
        default=None, ge=0,
        description="En dessous de ce nombre, aucun import n'est fait",
    )

    # --- A2-a : les deux menus déroulants simples ---
    # Ce sont des clés étrangères : la route vérifie qu'elles existent.
    # langue_id peut valoir null = "Toutes les langues" (campagnes génériques).
    langue_id: int | None = Field(
        default=None,
        description="Langue ciblée (null = toutes les langues)",
    )
    brevo_liste_id: int | None = Field(
        default=None, ge=1,
        description="Liste Brevo de destination",
    )

    # --- A2-b : le type et ses réglages liés ---
    # Le front ajuste décalage/passage selon le type, mais l'utilisateur
    # peut les corriger : on les accepte donc séparément.
    type_campagne_id: int | None = Field(
        default=None, ge=1,
        description="Type de campagne (préparation, remerciement...)",
    )
    decalage_jours: int | None = Field(
        default=None, ge=-30, le=30,
        description="Jours par rapport à aujourd'hui (+1 = demain, -2 = il y a 2 jours)",
    )
    exiger_passage: bool | None = Field(
        default=None,
        description="Le client doit être venu (contrôle d'accès validé)",
    )
    exiger_seance: bool | None = Field(
        default=None,
        description="Le produit doit avoir un horaire de séance",
    )

    # --- A3 : le ciblage produits ---
    mode_produits: str | None = Field(
        default=None,
        pattern="^(INCLURE|EXCLURE|AUCUN)$",
        description="INCLURE (seulement ces produits) / EXCLURE (tout sauf) / AUCUN",
    )
    groupe_produit_id: int | None = Field(
        default=None,
        description="Groupe de produits (null = aucun groupe)",
    )
    produits_ids: list[int] | None = Field(
        default=None,
        description="Produits ciblés individuellement (remplace la liste actuelle)",
    )

    # --- Mode expert : requête SQL personnalisée ---
    # Chaîne vide "" = revenir à la requête générée automatiquement.
    sql_personnalise: str | None = Field(
        default=None,
        description="Requête SQL écrite à la main (vide = requête générée)",
    )

    motif: str | None = Field(
        default=None, max_length=255,
        description="Raison de la modification, enregistrée dans l'historique",
    )

    @field_validator("nom", "tag_bi", "motif")
    @classmethod
    def nettoyer_texte(cls, valeur: str | None) -> str | None:
        """Retire les espaces superflus autour des textes."""
        if valeur is None:
            return None
        return valeur.strip() or None


# =====================================================================
#  HISTORIQUE — une ligne de l'historique d'une campagne.
#  Renvoyée par GET /campagnes/{id}/historique.
# =====================================================================
# =====================================================================
#  APERÇU SQL — les 2 requêtes générées pour une campagne.
#  Purement informatif : rien n'est exécuté.
# =====================================================================
class ApercuSQL(BaseModel):
    requete_temp: str = Field(description="Requête générée qui crée #TempResult")
    requete_final: str = Field(description="Requête générée finale + contacts de test")
    sql_personnalise: str | None = Field(
        default=None,
        description="Requête écrite à la main (null = on utilise la générée)",
    )


# =====================================================================
#  RÉSULTAT DU TEST — ce que la requête remonte de GTS.
#  Exécution SANS envoi vers Brevo.
# =====================================================================
class ResultatTest(BaseModel):
    nb_contacts: int = Field(description="Nombre de contacts extraits")
    colonnes: list[str] = Field(description="Noms des colonnes du résultat")
    lignes: list[list[str]] = Field(
        description="Aperçu des contacts (20 lignes maximum)"
    )
    tronque: bool = Field(
        description="TRUE s'il y a plus de contacts que ceux affichés"
    )


class HistoriqueEntree(SchemaBase):
    id: int
    action: str
    champ: str | None = None
    ancienne_valeur: str | None = None
    nouvelle_valeur: str | None = None
    motif: str | None = None
    user_id: int | None = None
    horodatage: datetime
