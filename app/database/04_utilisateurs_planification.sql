USE brevo_app;


CREATE TABLE IF NOT EXISTS roles (
    id           TINYINT UNSIGNED NOT NULL AUTO_INCREMENT,
    code         VARCHAR(30)      NOT NULL  COMMENT 'admin, marketing, lecture',
    libelle      VARCHAR(60)      NOT NULL,
    description  VARCHAR(255)     NULL,
    niveau       TINYINT UNSIGNED NOT NULL DEFAULT 10  COMMENT 'Hiérarchie : 100 = admin',
    systeme      BOOLEAN          NOT NULL DEFAULT FALSE,

    created_at   TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP
                                            ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_roles_code (code)
) ENGINE = InnoDB
  COMMENT = 'Rôles applicatifs';


CREATE TABLE IF NOT EXISTS users (
    id                   INT UNSIGNED     NOT NULL AUTO_INCREMENT,
    username             VARCHAR(100)     NOT NULL  COMMENT 'Identifiant AD ou login local',
    email                VARCHAR(150)     NOT NULL,
    nom                  VARCHAR(60)      NOT NULL,
    prenom               VARCHAR(60)      NOT NULL,

    source_auth          ENUM('ldap','local') NOT NULL DEFAULT 'ldap',
    password_hash        VARCHAR(255)     NULL  COMMENT 'Hash bcrypt, uniquement si source_auth=local',

    role_id              TINYINT UNSIGNED NOT NULL,
    actif                BOOLEAN          NOT NULL DEFAULT TRUE,

    -- Protection contre les tentatives répétées
    derniere_connexion   DATETIME         NULL,
    nb_echecs_connexion  SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    verrouille_jusqu_a   DATETIME         NULL,

    created_at           TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP
                                                   ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_users_username (username),
    UNIQUE KEY uq_users_email (email),
    KEY idx_users_actif (actif),

    CONSTRAINT fk_users_role
        FOREIGN KEY (role_id) REFERENCES roles (id)
        ON DELETE RESTRICT
) ENGINE = InnoDB
  COMMENT = 'Utilisateurs (LDAP ou compte local de secours)';


CREATE TABLE IF NOT EXISTS permissions (
    id           SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
    code         VARCHAR(60)       NOT NULL  COMMENT 'Ex : campagne.executer',
    libelle      VARCHAR(100)      NOT NULL,
    categorie    VARCHAR(50)       NOT NULL  COMMENT 'Regroupement dans l''interface',
    description  VARCHAR(255)      NULL,

    created_at   TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_permissions_code (code),
    KEY idx_permissions_categorie (categorie)
) ENGINE = InnoDB
  COMMENT = 'Permissions fines (utilisées en V2)';


CREATE TABLE IF NOT EXISTS role_permissions (
    role_id        TINYINT UNSIGNED  NOT NULL,
    permission_id  SMALLINT UNSIGNED NOT NULL,

    created_at     TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (role_id, permission_id),

    CONSTRAINT fk_rp_role
        FOREIGN KEY (role_id) REFERENCES roles (id)
        ON DELETE CASCADE,

    CONSTRAINT fk_rp_permission
        FOREIGN KEY (permission_id) REFERENCES permissions (id)
        ON DELETE CASCADE,

    KEY idx_rp_permission (permission_id)
) ENGINE = InnoDB
  COMMENT = 'Permissions accordées à chaque rôle';


CREATE TABLE IF NOT EXISTS sessions (
    id           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id      INT UNSIGNED    NOT NULL,
    token_hash   CHAR(64)        NOT NULL  COMMENT 'SHA-256 du jeton, jamais le jeton',
    ip           VARCHAR(45)     NULL      COMMENT '45 caractères : compatible IPv6',
    user_agent   VARCHAR(255)    NULL,

    cree_le      TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expire_le    DATETIME        NOT NULL,
    revoque      BOOLEAN         NOT NULL DEFAULT FALSE,

    PRIMARY KEY (id),
    UNIQUE KEY uq_sessions_token (token_hash),
    KEY idx_sessions_user (user_id, revoque),
    KEY idx_sessions_expire (expire_le),

    CONSTRAINT fk_sessions_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE
) ENGINE = InnoDB
  COMMENT = 'Sessions actives, révocables';


CREATE TABLE IF NOT EXISTS planifications (
    id                   SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
    nom                  VARCHAR(100)      NOT NULL,
    description          VARCHAR(255)      NULL,
    cron_expression      VARCHAR(60)       NOT NULL  COMMENT 'Ex : 0 8 * * *',
    timezone             VARCHAR(50)       NOT NULL DEFAULT 'Europe/Paris',

    actif                BOOLEAN           NOT NULL DEFAULT TRUE,
    prochaine_execution  DATETIME          NULL  COMMENT 'Calculée par le planificateur',
    derniere_execution   DATETIME          NULL,

    created_at           TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP
                                                    ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_planifications_nom (nom),
    KEY idx_planifications_actif (actif, prochaine_execution)
) ENGINE = InnoDB
  COMMENT = 'Horaires d''exécution automatique (syntaxe cron)';

SELECT
    TABLE_NAME    AS Table_creee,
    TABLE_COMMENT AS Description
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = 'brevo_app'
ORDER BY TABLE_NAME;
