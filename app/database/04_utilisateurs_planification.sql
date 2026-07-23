-- ============================================================
--  04 — UTILISATEURS, DROITS ET PLANIFICATION
--
--  Deux sujets sans rapport, mais réunis ici parce que la table
--  campagnes (fichier 05) a besoin des deux :
--      campagnes.created_by      -> users
--      campagnes.planification_id -> planifications
--
--  Exécution :
--    python executer.py 04_utilisateurs_planification.sql
-- ============================================================

USE brevo_app;


-- ------------------------------------------------------------
--  13. ROLES
--
--  Trois rôles en V1 : administrateur, marketing, lecture seule.
--
--  `niveau` donne une hiérarchie simple (100 > 50 > 10). Pratique
--  pour écrire « niveau >= 50 » plutôt que d'énumérer les rôles.
--
--  `systeme` protège les trois rôles de base : l'interface
--  refusera de les supprimer. On pourra en ajouter d'autres.
-- ------------------------------------------------------------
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


-- ------------------------------------------------------------
--  14. USERS
--
--  Deux modes d'authentification cohabitent :
--
--    source_auth = 'ldap'   -> Active Directory vérifie le mot
--                              de passe. password_hash reste NULL,
--                              aucun mot de passe n'est stocké ici.
--
--    source_auth = 'local'  -> mot de passe vérifié par
--                              l'application. Réservé au compte
--                              de secours : si l'AD tombe ou est
--                              mal configuré, tu gardes l'accès.
--
--  Dans les deux cas, c'est MySQL qui détermine les DROITS.
--  L'AD dit qui tu es, l'application dit ce que tu peux faire.
-- ------------------------------------------------------------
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


-- ------------------------------------------------------------
--  15. PERMISSIONS
--
--  Le détail fin des droits : campagne.creer, campagne.executer,
--  sql.editer, parametres.modifier...
--
--  En V1, les contrôles se font sur le rôle (3 valeurs).
--  Cette table est créée dès maintenant pour que la V2 ne soit
--  qu'un écran à ajouter, sans migration de la base.
-- ------------------------------------------------------------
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


-- ------------------------------------------------------------
--  16. ROLE_PERMISSIONS  (table de liaison)
-- ------------------------------------------------------------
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


-- ------------------------------------------------------------
--  17. SESSIONS
--
--  ⚠️  On stocke le HASH du jeton, jamais le jeton lui-même.
--
--  Même principe qu'un mot de passe : si la base fuite, les
--  jetons volés sont inutilisables. À chaque requête, le serveur
--  hache le jeton reçu et compare les empreintes.
--
--  Cette table permet de RÉVOQUER une session : déconnexion à
--  distance, départ d'un collaborateur, doute sur un accès.
-- ------------------------------------------------------------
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


-- ------------------------------------------------------------
--  18. PLANIFICATIONS
--
--  Remplace la Tâche planifiée Windows.
--
--  `cron_expression` utilise la syntaxe cron standard :
--      minute heure jour_du_mois mois jour_de_semaine
--
--      0 8 * * *     tous les jours à 8h00
--      30 6 * * 1    tous les lundis à 6h30
--      0 * * * *     toutes les heures
--
--  ⚠️  `timezone` est indispensable. Sans elle, une planification
--      à 8h00 se décalerait à 9h00 au passage à l'heure d'été.
--      Avec 'Europe/Paris', il est 8h00 toute l'année.
--
--  `prochaine_execution` est calculée par le planificateur et
--  affichée dans l'interface : tu sais toujours quand ça tourne.
-- ------------------------------------------------------------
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


-- ------------------------------------------------------------
--  Vérification
-- ------------------------------------------------------------
SELECT
    TABLE_NAME    AS Table_creee,
    TABLE_COMMENT AS Description
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = 'brevo_app'
ORDER BY TABLE_NAME;
