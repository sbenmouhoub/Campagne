USE brevo_app;

CREATE TABLE IF NOT EXISTS types_campagne (
    id                        TINYINT UNSIGNED NOT NULL AUTO_INCREMENT,
    code                      VARCHAR(40)      NOT NULL  COMMENT 'PREPARATION, REMERCIEMENT...',
    libelle                   VARCHAR(80)      NOT NULL,
    description               VARCHAR(255)     NULL,

    -- Valeurs pré-remplies dans le formulaire de création
    decalage_jours_defaut     SMALLINT         NOT NULL DEFAULT 1
                                               COMMENT 'SIGNÉ : +1 préparation, -2 remerciement',
    exiger_passage_defaut     BOOLEAN          NOT NULL DEFAULT FALSE,
    exiger_seance_defaut      BOOLEAN          NOT NULL DEFAULT FALSE,
    format_import_defaut_id   SMALLINT UNSIGNED NULL,
    template_sql_defaut_id    SMALLINT UNSIGNED NULL,

    couleur                   CHAR(7)          NULL  COMMENT 'Couleur du badge, ex : #2563eb',
    ordre                     SMALLINT UNSIGNED NOT NULL DEFAULT 100,
    systeme                   BOOLEAN          NOT NULL DEFAULT FALSE,
    actif                     BOOLEAN          NOT NULL DEFAULT TRUE,

    created_at                TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at                TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP
                                                        ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_types_campagne_code (code),

    CONSTRAINT fk_types_format
        FOREIGN KEY (format_import_defaut_id) REFERENCES formats_import (id)
        ON DELETE SET NULL,

    CONSTRAINT fk_types_template
        FOREIGN KEY (template_sql_defaut_id) REFERENCES templates_sql (id)
        ON DELETE SET NULL
) ENGINE = InnoDB
  COMMENT = 'Types de campagne : préréglages réutilisables';


CREATE TABLE IF NOT EXISTS campagnes (
    id                    INT UNSIGNED      NOT NULL AUTO_INCREMENT,
    code                  VARCHAR(60)       NOT NULL  COMMENT 'PREP_VG_FR, REM_BRUNCH...',
    nom                   VARCHAR(120)      NOT NULL,
    description           TEXT              NULL,

    type_campagne_id      TINYINT UNSIGNED  NOT NULL,
    brevo_liste_id        SMALLINT UNSIGNED NOT NULL,
    langue_id             TINYINT UNSIGNED  NULL  COMMENT 'NULL = toutes langues',

    -- ---- CIBLAGE : les 6 paramètres qui construisent le SQL ----
    decalage_jours        SMALLINT          NOT NULL DEFAULT 1
                                            COMMENT 'Jours par rapport à aujourd''hui (+1, -2...)',
    mode_produits         ENUM('INCLURE','EXCLURE','AUCUN') NOT NULL DEFAULT 'INCLURE',
    groupe_produit_id     SMALLINT UNSIGNED NULL  COMMENT 'Groupe à inclure ou exclure',
    exiger_passage        BOOLEAN           NOT NULL DEFAULT FALSE
                                            COMMENT 'Bloc EXISTS(Passage) : le client est venu',
    exiger_seance         BOOLEAN           NOT NULL DEFAULT FALSE
                                            COMMENT 'VP.fk_seance IS NOT NULL',

    -- ---- IMPORT ----
    format_import_id      SMALLINT UNSIGNED NOT NULL,
    template_sql_id       SMALLINT UNSIGNED NOT NULL,
    sql_personnalise      TEXT              NULL
                                            COMMENT 'Mode expert, réservé au rôle administrateur',
    vider_liste_avant     BOOLEAN           NOT NULL DEFAULT TRUE,
    seuil_min_contacts    INT UNSIGNED      NOT NULL DEFAULT 1
                                            COMMENT 'En dessous, aucun import (remplace le > 1 du moteur)',
    contacts_test_actifs  BOOLEAN           NOT NULL DEFAULT TRUE,

    -- ---- PILOTAGE ----
    tag_bi                VARCHAR(120)      NOT NULL  COMMENT 'Tag Brevo, sert au suivi statistique',
    actif                 BOOLEAN           NOT NULL DEFAULT FALSE  COMMENT 'Le ON/OFF',
    planification_id      SMALLINT UNSIGNED NULL,
    ordre_execution       SMALLINT UNSIGNED NOT NULL DEFAULT 100,

    -- Garde-fou : une campagne jamais testée ne peut pas être activée
    derniere_validation   DATETIME          NULL,

    -- Suppression logique : l'historique et les statistiques
    -- des exécutions passées ne sont jamais détruits
    supprime              BOOLEAN           NOT NULL DEFAULT FALSE,

    created_by            INT UNSIGNED      NULL,
    updated_by            INT UNSIGNED      NULL,
    created_at            TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at            TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP
                                                     ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_campagnes_code (code),
    KEY idx_campagnes_actives (actif, supprime),
    KEY idx_campagnes_type (type_campagne_id),
    KEY idx_campagnes_planif (planification_id),

    CONSTRAINT fk_campagnes_type
        FOREIGN KEY (type_campagne_id) REFERENCES types_campagne (id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_campagnes_liste
        FOREIGN KEY (brevo_liste_id) REFERENCES brevo_listes (id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_campagnes_langue
        FOREIGN KEY (langue_id) REFERENCES langues (id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_campagnes_groupe
        FOREIGN KEY (groupe_produit_id) REFERENCES groupes_produits (id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_campagnes_format
        FOREIGN KEY (format_import_id) REFERENCES formats_import (id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_campagnes_template
        FOREIGN KEY (template_sql_id) REFERENCES templates_sql (id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_campagnes_planification
        FOREIGN KEY (planification_id) REFERENCES planifications (id)
        ON DELETE SET NULL,

    CONSTRAINT fk_campagnes_created_by
        FOREIGN KEY (created_by) REFERENCES users (id)
        ON DELETE SET NULL,

    CONSTRAINT fk_campagnes_updated_by
        FOREIGN KEY (updated_by) REFERENCES users (id)
        ON DELETE SET NULL
) ENGINE = InnoDB
  COMMENT = 'Les campagnes emailing — remplace campagnes.py';


CREATE TABLE IF NOT EXISTS campagne_produits (
    campagne_id  INT UNSIGNED NOT NULL,
    produit_id   INT UNSIGNED NOT NULL,

    created_at   TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (campagne_id, produit_id),

    CONSTRAINT fk_cp_campagne
        FOREIGN KEY (campagne_id) REFERENCES campagnes (id)
        ON DELETE CASCADE,

    CONSTRAINT fk_cp_produit
        FOREIGN KEY (produit_id) REFERENCES produits (id)
        ON DELETE RESTRICT,

    KEY idx_cp_produit (produit_id)
) ENGINE = InnoDB
  COMMENT = 'Produits ciblés individuellement par une campagne';


CREATE TABLE IF NOT EXISTS campagne_filtres (
    id                  INT UNSIGNED      NOT NULL AUTO_INCREMENT,
    campagne_id         INT UNSIGNED      NOT NULL,
    champ_filtrable_id  SMALLINT UNSIGNED NOT NULL,

    operateur           ENUM('EGAL','DIFFERENT','SUPERIEUR','SUPERIEUR_EGAL',
                             'INFERIEUR','INFERIEUR_EGAL','ENTRE',
                             'DANS','PAS_DANS','COMMENCE_PAR','CONTIENT',
                             'EST_NUL','EST_NON_NUL') NOT NULL,

    valeur              VARCHAR(500)      NULL  COMMENT 'Valeur saisie, ou liste séparée par des virgules',
    valeur_fin          VARCHAR(500)      NULL  COMMENT 'Seconde borne pour ENTRE',
    connecteur          ENUM('ET','OU')   NOT NULL DEFAULT 'ET',
    ordre               SMALLINT UNSIGNED NOT NULL DEFAULT 100,

    created_at          TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP
                                                   ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    KEY idx_cf_campagne (campagne_id, ordre),

    CONSTRAINT fk_cf_campagne
        FOREIGN KEY (campagne_id) REFERENCES campagnes (id)
        ON DELETE CASCADE,

    CONSTRAINT fk_cf_champ
        FOREIGN KEY (champ_filtrable_id) REFERENCES champs_filtrables (id)
        ON DELETE RESTRICT
) ENGINE = InnoDB
  COMMENT = 'Filtres dynamiques appliqués à une campagne';


CREATE TABLE IF NOT EXISTS campagne_contacts_test (
    campagne_id      INT UNSIGNED      NOT NULL,
    contact_test_id  SMALLINT UNSIGNED NOT NULL,

    created_at       TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (campagne_id, contact_test_id),

    CONSTRAINT fk_cct_campagne
        FOREIGN KEY (campagne_id) REFERENCES campagnes (id)
        ON DELETE CASCADE,

    CONSTRAINT fk_cct_contact
        FOREIGN KEY (contact_test_id) REFERENCES contacts_test (id)
        ON DELETE CASCADE,

    KEY idx_cct_contact (contact_test_id)
) ENGINE = InnoDB
  COMMENT = 'Contacts de test rattachés à une campagne';


SELECT
    TABLE_NAME    AS Table_creee,
    TABLE_COMMENT AS Description
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = 'brevo_app'
ORDER BY TABLE_NAME;
