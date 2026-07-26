USE brevo_app;
CREATE TABLE IF NOT EXISTS langues (
    id                 TINYINT UNSIGNED NOT NULL AUTO_INCREMENT,
    code               CHAR(2)          NOT NULL  COMMENT 'FR, EN, ES',
    libelle_gts        VARCHAR(30)      NOT NULL  COMMENT 'Valeur telle qu''écrite dans GTS',
    libelle_affichage  VARCHAR(50)      NOT NULL  COMMENT 'Libellé montré dans l''interface',
    actif              BOOLEAN          NOT NULL DEFAULT TRUE,

    created_at         TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at         TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP
                                                 ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_langues_code (code)
) ENGINE = InnoDB
  COMMENT = 'Langues des produits (filtre SUBSTRING(Pr_code,7,2))';


CREATE TABLE IF NOT EXISTS produits (
    id              INT UNSIGNED    NOT NULL AUTO_INCREMENT,
    gts_produit_id  BIGINT UNSIGNED NOT NULL  COMMENT 'Produit.Pr_id dans GTS',
    libelle         VARCHAR(150)    NOT NULL,
    code_produit    VARCHAR(30)     NULL      COMMENT 'Pr_code, renseigné si connu',
    description     VARCHAR(255)    NULL,
    actif           BOOLEAN         NOT NULL DEFAULT TRUE,

    created_at      TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP
                                             ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_produits_gts (gts_produit_id),
    KEY idx_produits_actif (actif)
) ENGINE = InnoDB
  COMMENT = 'Catalogue des produits GTS';

CREATE TABLE IF NOT EXISTS groupes_produits (
    id           SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
    nom          VARCHAR(100)      NOT NULL,
    description  VARCHAR(255)      NULL,
    actif        BOOLEAN           NOT NULL DEFAULT TRUE,

    created_at   TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP
                                             ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_groupes_nom (nom)
) ENGINE = InnoDB
  COMMENT = 'Ensembles de produits réutilisables par les campagnes';


CREATE TABLE IF NOT EXISTS groupe_produit_items (
    groupe_produit_id  SMALLINT UNSIGNED NOT NULL,
    produit_id         INT UNSIGNED      NOT NULL,

    created_at         TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (groupe_produit_id, produit_id),

    CONSTRAINT fk_gpi_groupe
        FOREIGN KEY (groupe_produit_id) REFERENCES groupes_produits (id)
        ON DELETE CASCADE,

    CONSTRAINT fk_gpi_produit
        FOREIGN KEY (produit_id) REFERENCES produits (id)
        ON DELETE RESTRICT,

    KEY idx_gpi_produit (produit_id)
) ENGINE = InnoDB
  COMMENT = 'Liaison groupes <-> produits';


SELECT
    TABLE_NAME    AS Table_creee,
    TABLE_COMMENT AS Description
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = 'brevo_app'
ORDER BY TABLE_NAME;
