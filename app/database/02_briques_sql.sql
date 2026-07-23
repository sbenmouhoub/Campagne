-- ============================================================
--  02 — LES BRIQUES SQL
--
--  Ces 5 tables décrivent COMMENT construire une requête,
--  sans qu'aucun SQL ne soit écrit dans le code Python.
--
--  Elles remplacent le contenu figé de :
--    requete_preparation.py / requete_preparation_temp.py
--    requete_remerciment.py / requete_temp_remerciment.py
--
--  Exécution :
--    python executer.py 02_briques_sql.sql
-- ============================================================

USE brevo_app;


-- ------------------------------------------------------------
--  5. CHAMPS_FILTRABLES  —  la liste blanche du WHERE
--
--  L'utilisateur ne tape JAMAIS de SQL. Il choisit un champ
--  dans cette liste, un opérateur, une valeur. Le serveur
--  assemble la requête à partir de `expression_sql`.
--
--  C'est la garantie anti-injection : la partie SQL ne vient
--  jamais de la saisie utilisateur, mais de cette table que
--  seul un administrateur alimente.
--
--  Ajouter « Montant de la vente » = 1 ligne ici, et tout le
--  monde peut l'utiliser dans ses campagnes.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS champs_filtrables (
    id                    SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
    code                  VARCHAR(50)       NOT NULL  COMMENT 'Identifiant technique : produit, langue_produit...',
    libelle               VARCHAR(100)      NOT NULL  COMMENT 'Nom affiché dans l''interface',
    expression_sql        VARCHAR(255)      NOT NULL  COMMENT 'Fragment SQL, ex : p.fk_produit',
    type_donnee           ENUM('texte','nombre','date','booleen','liste') NOT NULL,
    operateurs_autorises  JSON              NOT NULL  COMMENT 'Ex : ["DANS","PAS_DANS"]',
    table_source          VARCHAR(60)       NULL      COMMENT 'Table GTS d''origine, pour information',
    aide                  VARCHAR(255)      NULL      COMMENT 'Explication montrée à l''utilisateur',
    systeme               BOOLEAN           NOT NULL DEFAULT FALSE
                                            COMMENT 'TRUE = requis par le moteur, non supprimable',
    ordre                 SMALLINT UNSIGNED NOT NULL DEFAULT 100,
    actif                 BOOLEAN           NOT NULL DEFAULT TRUE,

    created_at            TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at            TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP
                                                     ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_champs_filtrables_code (code),
    KEY idx_champs_filtrables_actif (actif, ordre)
) ENGINE = InnoDB
  COMMENT = 'Liste blanche des champs utilisables dans un filtre';


-- ------------------------------------------------------------
--  6. CHAMPS_EXTRAITS  —  la liste blanche du SELECT
--
--  Les colonnes remontées de GTS. Aujourd'hui figées dans le
--  SELECT DISTINCT des fichiers de requêtes.
--
--  `alias` est le nom de la colonne dans le résultat. C'est lui
--  qui fait le lien avec formats_import : impossible que le
--  nombre de colonnes se désynchronise de l'en-tête CSV.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS champs_extraits (
    id              SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
    code            VARCHAR(50)       NOT NULL,
    libelle         VARCHAR(100)      NOT NULL,
    expression_sql  VARCHAR(255)      NOT NULL  COMMENT 'Ex : CONVERT(date, VP.Vp_datedebut)',
    alias           VARCHAR(60)       NOT NULL  COMMENT 'Nom de la colonne dans le résultat',
    type_donnee     ENUM('texte','nombre','date','heure','booleen') NOT NULL,
    obligatoire     BOOLEAN           NOT NULL DEFAULT FALSE
                                      COMMENT 'TRUE = toujours extrait (ex : Email)',
    ordre           SMALLINT UNSIGNED NOT NULL DEFAULT 100,
    actif           BOOLEAN           NOT NULL DEFAULT TRUE,

    created_at      TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP
                                               ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_champs_extraits_code (code),
    UNIQUE KEY uq_champs_extraits_alias (alias),
    KEY idx_champs_extraits_actif (actif, ordre)
) ENGINE = InnoDB
  COMMENT = 'Liste blanche des colonnes extraites de GTS';


-- ------------------------------------------------------------
--  7. FORMATS_IMPORT  —  l'en-tête CSV envoyé à Brevo
--
--  Corrige le décalage de colonnes du code actuel : le corps
--  contient 7 colonnes alors que l'en-tête en déclare 4 ou 6.
--
--  `colonnes` (JSON) lie chaque alias SQL à son attribut Brevo :
--    [{"alias": "Email",     "attribut_brevo": "EMAIL"},
--     {"alias": "Telephone", "attribut_brevo": "SMS"}]
--
--  L'en-tête ET les lignes sont générés depuis cette même liste :
--  la désynchronisation devient impossible.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS formats_import (
    id           SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
    nom          VARCHAR(100)      NOT NULL,
    description  VARCHAR(255)      NULL,
    colonnes     JSON              NOT NULL  COMMENT 'Correspondance alias SQL -> attribut Brevo',
    separateur   CHAR(1)           NOT NULL DEFAULT ';',
    actif        BOOLEAN           NOT NULL DEFAULT TRUE,

    created_at   TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP
                                            ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_formats_nom (nom)
) ENGINE = InnoDB
  COMMENT = 'Format du fichier envoyé à Brevo';


-- ------------------------------------------------------------
--  8. TEMPLATES_SQL  —  le squelette de la requête
--
--  Le texte SQL avec des emplacements nommés que le backend
--  remplit selon la campagne :
--      {{colonnes}}      -> depuis champs_extraits
--      {{filtres}}       -> depuis campagne_filtres
--      {{decalage}}      -> +1 ou -2
--      {{bloc_passage}}  -> le EXISTS(Passage) ou rien
--
--  version + parent_id permettent de modifier un template sans
--  toucher aux campagnes existantes : elles restent sur la v1,
--  tu testes la v2, et tu peux revenir en arrière.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS templates_sql (
    id           SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
    nom          VARCHAR(100)      NOT NULL,
    description  VARCHAR(255)      NULL,
    corps_temp   TEXT              NOT NULL  COMMENT 'Requête créant #TempResult',
    corps_final  TEXT              NOT NULL  COMMENT 'Requête finale + contacts de test',
    variables    JSON              NULL      COMMENT 'Emplacements attendus, pour validation',
    version      SMALLINT UNSIGNED NOT NULL DEFAULT 1,
    parent_id    SMALLINT UNSIGNED NULL      COMMENT 'Version dont celle-ci est issue',
    actif        BOOLEAN           NOT NULL DEFAULT TRUE,

    created_at   TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP
                                            ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_templates_nom_version (nom, version),

    CONSTRAINT fk_templates_parent
        FOREIGN KEY (parent_id) REFERENCES templates_sql (id)
        ON DELETE SET NULL
) ENGINE = InnoDB
  COMMENT = 'Squelettes de requêtes SQL, versionnés';


-- ------------------------------------------------------------
--  9. CONTACTS_TEST
--
--  Aujourd'hui écrits en dur dans le SQL, avec des UNION ALL :
--      SELECT ..., 'Benmouhoub', 'Soufiane', 'sbenmouhoub@...'
--
--  Ils deviennent des données : on en ajoute, on en désactive,
--  depuis l'interface.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS contacts_test (
    id          SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
    nom         VARCHAR(60)       NOT NULL,
    prenom      VARCHAR(60)       NOT NULL,
    email       VARCHAR(150)      NOT NULL,
    telephone   VARCHAR(30)       NULL,
    actif       BOOLEAN           NOT NULL DEFAULT TRUE,

    created_at  TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP
                                           ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_contacts_test_email (email)
) ENGINE = InnoDB
  COMMENT = 'Contacts internes ajoutés aux imports pour vérification';


-- ------------------------------------------------------------
--  Vérification
-- ------------------------------------------------------------
SELECT
    TABLE_NAME    AS Table_creee,
    TABLE_COMMENT AS Description
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = 'brevo_app'
ORDER BY TABLE_NAME;
