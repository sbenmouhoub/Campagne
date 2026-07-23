-- ============================================================
--  03 — BREVO ET CONNEXIONS SQL SERVER
--
--  Remplace les variables du fichier .env :
--      BREVO_API_KEY, GTS_SQL_*, BI_SQL_*
--
--  Pourquoi les sortir du .env ?
--    Tu as plusieurs comptes Brevo, chacun avec sa propre clé.
--    Un fichier .env ne gère qu'une seule valeur par variable.
--    En base, on en ajoute autant qu'on veut depuis l'interface.
--
--  ⚠️  Les secrets sont stockés CHIFFRÉS (Fernet / AES-128).
--      La clé de chiffrement, elle, reste dans le .env
--      (ENCRYPTION_KEY). Elle n'est jamais en base.
--      Lire la table ne donne donc accès à rien.
--
--  Exécution :
--    python executer.py 03_brevo_connexions.sql
-- ============================================================

USE brevo_app;


-- ------------------------------------------------------------
--  10. BREVO_COMPTES
--
--  Un compte Brevo = une clé API.
--  Le moteur choisit automatiquement la bonne clé selon la
--  liste visée par la campagne.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS brevo_comptes (
    id                TINYINT UNSIGNED NOT NULL AUTO_INCREMENT,
    nom               VARCHAR(100)     NOT NULL,
    description       VARCHAR(255)     NULL,
    api_key_chiffree  VARBINARY(512)   NOT NULL  COMMENT 'Clé API Brevo chiffrée (Fernet)',

    -- Résultat du dernier test de connexion
    derniere_verif    DATETIME         NULL,
    statut_verif      ENUM('jamais','ok','erreur') NOT NULL DEFAULT 'jamais',
    message_verif     VARCHAR(255)     NULL,

    actif             BOOLEAN          NOT NULL DEFAULT TRUE,
    created_at        TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP
                                                ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_brevo_comptes_nom (nom)
) ENGINE = InnoDB
  COMMENT = 'Comptes Brevo, une clé API par compte';


-- ------------------------------------------------------------
--  11. BREVO_LISTES
--
--  Les listes de contacts, rattachées à leur compte.
--  `list_id_brevo` est l'identifiant côté Brevo (6, 7, 13, 18...),
--  celui qui était écrit en dur dans campagnes.py.
--
--  L'unicité porte sur (compte, liste) : deux comptes différents
--  peuvent tout à fait avoir chacun une liste n° 6.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS brevo_listes (
    id                 SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
    brevo_compte_id    TINYINT UNSIGNED  NOT NULL,
    list_id_brevo      INT UNSIGNED      NOT NULL  COMMENT 'Identifiant de la liste chez Brevo',
    nom                VARCHAR(150)      NOT NULL,
    dossier_brevo      VARCHAR(100)      NULL,

    -- Rafraîchi par la synchronisation, pour affichage seulement
    nb_contacts_cache  INT UNSIGNED      NOT NULL DEFAULT 0,
    derniere_sync      DATETIME          NULL,

    actif              BOOLEAN           NOT NULL DEFAULT TRUE,
    created_at         TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at         TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP
                                                   ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_brevo_listes (brevo_compte_id, list_id_brevo),

    CONSTRAINT fk_brevo_listes_compte
        FOREIGN KEY (brevo_compte_id) REFERENCES brevo_comptes (id)
        ON DELETE RESTRICT
) ENGINE = InnoDB
  COMMENT = 'Listes de contacts Brevo';


-- ------------------------------------------------------------
--  12. CONNEXIONS_SQL
--
--  Les bases SQL Server : GTS (source des contacts) et BI
--  (destination des statistiques).
--
--  `lecture_seule` documente l'intention : le compte GTS ne doit
--  faire que des SELECT. L'application refusera d'exécuter autre
--  chose sur une connexion marquée en lecture seule — deuxième
--  barrière en plus des droits SQL Server eux-mêmes.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS connexions_sql (
    id              TINYINT UNSIGNED NOT NULL AUTO_INCREMENT,
    code            VARCHAR(30)      NOT NULL  COMMENT 'GTS, BI',
    nom             VARCHAR(100)     NOT NULL,
    usage_prevu     ENUM('source_contacts','statistiques','autre') NOT NULL,

    serveur         VARCHAR(150)     NOT NULL,
    base            VARCHAR(100)     NOT NULL,
    utilisateur     VARCHAR(100)     NOT NULL,
    mdp_chiffre     VARBINARY(512)   NOT NULL  COMMENT 'Mot de passe chiffré (Fernet)',
    driver          VARCHAR(80)      NOT NULL DEFAULT 'ODBC Driver 18 for SQL Server',
    options         VARCHAR(255)     NULL      COMMENT 'Ex : TrustServerCertificate=yes',

    lecture_seule   BOOLEAN          NOT NULL DEFAULT TRUE,

    derniere_verif  DATETIME         NULL,
    statut_verif    ENUM('jamais','ok','erreur') NOT NULL DEFAULT 'jamais',
    message_verif   VARCHAR(255)     NULL,

    actif           BOOLEAN          NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP
                                              ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_connexions_code (code)
) ENGINE = InnoDB
  COMMENT = 'Connexions SQL Server (GTS, BI)';


-- ------------------------------------------------------------
--  Vérification
-- ------------------------------------------------------------
SELECT
    TABLE_NAME    AS Table_creee,
    TABLE_COMMENT AS Description
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = 'brevo_app'
ORDER BY TABLE_NAME;
