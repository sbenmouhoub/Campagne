USE brevo_app;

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


SELECT
    TABLE_NAME    AS Table_creee,
    TABLE_COMMENT AS Description
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = 'brevo_app'
ORDER BY TABLE_NAME;
