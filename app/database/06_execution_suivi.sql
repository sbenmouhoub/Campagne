-- ============================================================
--  06 — EXÉCUTION, LOGS, STATISTIQUES, CONFIGURATION
--
--  Remplace :
--    - les fichiers .log écrits sur disque par lib_log.py
--    - la table BI BRV_FIABILITE_TRANSACTIONNEL
--    - le script fiabilite_contacts_charges.py
--
--  Rappel du défaut corrigé ici : aujourd'hui le lien entre une
--  campagne et sa statistique se fait par COMPARAISON DE CHAÎNES
--  sur le tag. Or les tags de campagnes.py et ceux de
--  fiabilite_contacts_charges.py ne correspondent pas :
--      "Campagne_préparation_VG_FR"
--      "Campagne_préparation_visite_guidée_FR"
--  L'UPDATE ne trouve donc jamais sa ligne, et NB_EMAILS_ENVOYES
--  reste à 0 en permanence.
--
--  Ici, le lien est une CLÉ ÉTRANGÈRE. Il ne peut plus se rompre.
--
--  Exécution :
--    python executer.py 06_execution_suivi.sql
-- ============================================================

USE brevo_app;


-- ------------------------------------------------------------
--  24. EXECUTIONS
--
--  Une ligne par lancement de campagne, réussi ou non.
--
--  Le statut 'ignore' correspond au `continue` du moteur actuel
--  quand la campagne est désactivée : aujourd'hui il ne laisse
--  aucune trace. Ici, on saura qu'elle a été volontairement
--  sautée, et pourquoi.
--
--  `sql_execute` conserve la requête réellement envoyée à GTS.
--  Indispensable pour comprendre un import qui remonte 0 contact.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS executions (
    id                     BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    campagne_id            INT UNSIGNED    NOT NULL,

    declencheur            ENUM('cron','manuel','test','api') NOT NULL DEFAULT 'cron',
    user_id                INT UNSIGNED    NULL  COMMENT 'Qui a lancé, si déclenchement manuel',
    mode_test              BOOLEAN         NOT NULL DEFAULT FALSE
                                           COMMENT 'TRUE = aucun envoi vers Brevo',

    statut                 ENUM('en_attente','en_cours','succes','erreur','annule','ignore')
                                           NOT NULL DEFAULT 'en_attente',

    date_debut             DATETIME        NULL,
    date_fin               DATETIME        NULL,
    duree_secondes         DECIMAL(10,2)   NULL,

    -- Les chiffres qui alimentent le tableau de bord
    nb_contacts_gts        INT UNSIGNED    NULL  COMMENT 'Contacts remontés par la requête',
    nb_contacts_charges    INT UNSIGNED    NULL  COMMENT 'Contacts acceptés par Brevo',
    nb_contacts_supprimes  INT UNSIGNED    NULL  COMMENT 'Vidage de la liste avant import',

    brevo_process_id       VARCHAR(60)     NULL  COMMENT 'Identifiant du traitement Brevo',
    message_erreur         TEXT            NULL,
    sql_execute            MEDIUMTEXT      NULL  COMMENT 'Requête réellement envoyée à GTS',

    created_at             TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    KEY idx_executions_campagne (campagne_id, date_debut),
    KEY idx_executions_statut (statut, date_debut),
    KEY idx_executions_date (date_debut),

    CONSTRAINT fk_executions_campagne
        FOREIGN KEY (campagne_id) REFERENCES campagnes (id)
        ON DELETE CASCADE,

    CONSTRAINT fk_executions_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE SET NULL
) ENGINE = InnoDB
  COMMENT = 'Historique des exécutions de campagnes';


-- ------------------------------------------------------------
--  25. EXECUTION_LOGS
--
--  Le détail étape par étape. Remplace les fichiers .log.
--
--  Pourquoi en base plutôt qu'en fichier ?
--    - consultable depuis l'interface, filtrable, exportable
--    - rattaché à son exécution par clé étrangère
--    - plus de fichiers nommés d'après sys.argv[0]
--
--  DATETIME(3) = précision à la milliseconde. Nécessaire pour
--  ordonner correctement des étapes rapprochées.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS execution_logs (
    id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    execution_id  BIGINT UNSIGNED NOT NULL,

    niveau        ENUM('DEBUG','INFO','WARN','ERROR') NOT NULL DEFAULT 'INFO',
    etape         ENUM('demarrage','verification','vidage_liste','requete_sql',
                       'formatage','import_brevo','ecriture_bi','notification','fin')
                                  NOT NULL,

    message       VARCHAR(500)    NOT NULL,
    detail        TEXT            NULL  COMMENT 'Trace complète en cas d''erreur',
    duree_ms      INT UNSIGNED    NULL  COMMENT 'Durée de l''étape',

    horodatage    DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3),

    PRIMARY KEY (id),
    KEY idx_logs_execution (execution_id, horodatage),
    KEY idx_logs_niveau (niveau, horodatage),

    CONSTRAINT fk_logs_execution
        FOREIGN KEY (execution_id) REFERENCES executions (id)
        ON DELETE CASCADE
) ENGINE = InnoDB
  COMMENT = 'Journal détaillé, étape par étape';


-- ------------------------------------------------------------
--  26. CAMPAGNE_HISTORIQUE
--
--  Qui a modifié quoi, quand, et pourquoi.
--
--  Une ligne par champ modifié : on sait précisément que
--  « Sophie a désactivé PREP_BRUNCH le 12/08 à 14h32,
--    motif : fermeture du restaurant ».
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS campagne_historique (
    id                BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    campagne_id       INT UNSIGNED    NOT NULL,
    user_id           INT UNSIGNED    NULL,

    action            ENUM('creation','modification','activation','desactivation',
                           'duplication','suppression','restauration','test')
                                      NOT NULL,

    champ             VARCHAR(60)     NULL  COMMENT 'Colonne modifiée, si action=modification',
    ancienne_valeur   TEXT            NULL,
    nouvelle_valeur   TEXT            NULL,
    motif             VARCHAR(255)    NULL  COMMENT 'Raison saisie par l''utilisateur',

    horodatage        DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3),

    PRIMARY KEY (id),
    KEY idx_hist_campagne (campagne_id, horodatage),
    KEY idx_hist_user (user_id),

    CONSTRAINT fk_hist_campagne
        FOREIGN KEY (campagne_id) REFERENCES campagnes (id)
        ON DELETE CASCADE,

    CONSTRAINT fk_hist_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE SET NULL
) ENGINE = InnoDB
  COMMENT = 'Journal des modifications de campagnes';


-- ------------------------------------------------------------
--  27. STATISTIQUES_CAMPAGNES
--
--  Remplace BRV_FIABILITE_TRANSACTIONNEL.
--
--  Le lien vers la campagne est une CLÉ ÉTRANGÈRE, plus une
--  comparaison de chaînes sur le tag. C'est ce qui corrige le
--  défaut où NB_EMAILS_ENVOYES restait à 0.
--
--  Les 3 premières colonnes viennent de NOUS (ce qu'on a extrait
--  et chargé). Les suivantes viennent de l'API Brevo.
--
--  UNIQUE (campagne_id, date_envoi) : la synchronisation peut
--  tourner plusieurs fois par jour sans créer de doublons.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS statistiques_campagnes (
    id                     BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    campagne_id            INT UNSIGNED    NOT NULL,
    execution_id           BIGINT UNSIGNED NULL,
    date_envoi             DATE            NOT NULL,

    -- Mesuré par l'application
    nb_contacts_gts        INT UNSIGNED    NOT NULL DEFAULT 0,
    nb_contacts_charges    INT UNSIGNED    NOT NULL DEFAULT 0,

    -- Remonté depuis l'API Brevo
    nb_emails_envoyes      INT UNSIGNED    NOT NULL DEFAULT 0,
    nb_delivres            INT UNSIGNED    NOT NULL DEFAULT 0,
    nb_ouvertures          INT UNSIGNED    NOT NULL DEFAULT 0,
    nb_clics               INT UNSIGNED    NOT NULL DEFAULT 0,
    nb_bounces_hard        INT UNSIGNED    NOT NULL DEFAULT 0,
    nb_bounces_soft        INT UNSIGNED    NOT NULL DEFAULT 0,
    nb_desinscriptions     INT UNSIGNED    NOT NULL DEFAULT 0,
    nb_plaintes            INT UNSIGNED    NOT NULL DEFAULT 0,

    date_maj               DATETIME        NULL  COMMENT 'Dernière synchronisation Brevo',
    created_at             TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at             TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP
                                                    ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_stats_campagne_date (campagne_id, date_envoi),
    KEY idx_stats_date (date_envoi),

    CONSTRAINT fk_stats_campagne
        FOREIGN KEY (campagne_id) REFERENCES campagnes (id)
        ON DELETE CASCADE,

    CONSTRAINT fk_stats_execution
        FOREIGN KEY (execution_id) REFERENCES executions (id)
        ON DELETE SET NULL
) ENGINE = InnoDB
  COMMENT = 'Statistiques par campagne et par jour';


-- ------------------------------------------------------------
--  28. NOTIFICATIONS                                    [V2]
--
--  Règles d'alerte : quel événement, vers qui, quand.
--  Table créée maintenant pour éviter une migration en V2.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notifications (
    id               SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
    nom              VARCHAR(100)      NOT NULL,
    evenement        ENUM('execution_succes','execution_erreur','campagne_desactivee',
                          'rapport_quotidien','rapport_hebdomadaire','seuil_anormal',
                          'connexion_echouee') NOT NULL,
    canal            ENUM('email')     NOT NULL DEFAULT 'email',
    destinataires    JSON              NOT NULL  COMMENT 'Liste d''adresses',
    cron_expression  VARCHAR(60)       NULL      COMMENT 'Pour les rapports périodiques',
    modele_sujet     VARCHAR(255)      NULL,
    actif            BOOLEAN           NOT NULL DEFAULT TRUE,

    created_at       TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at       TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP
                                                 ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_notifications_nom (nom)
) ENGINE = InnoDB
  COMMENT = 'Règles de notification (V2)';


-- ------------------------------------------------------------
--  29. NOTIFICATIONS_ENVOYEES                           [V2]
--
--  Trace des envois : permet de savoir si l'alerte est bien
--  partie, et d'éviter d'envoyer dix fois la même.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notifications_envoyees (
    id               BIGINT UNSIGNED   NOT NULL AUTO_INCREMENT,
    notification_id  SMALLINT UNSIGNED NOT NULL,
    execution_id     BIGINT UNSIGNED   NULL,

    destinataires    TEXT              NOT NULL,
    sujet            VARCHAR(255)      NULL,
    statut           ENUM('envoye','erreur') NOT NULL,
    message_erreur   VARCHAR(255)      NULL,

    horodatage       DATETIME(3)       NOT NULL DEFAULT CURRENT_TIMESTAMP(3),

    PRIMARY KEY (id),
    KEY idx_notif_env_notif (notification_id, horodatage),

    CONSTRAINT fk_notif_env_notif
        FOREIGN KEY (notification_id) REFERENCES notifications (id)
        ON DELETE CASCADE,

    CONSTRAINT fk_notif_env_execution
        FOREIGN KEY (execution_id) REFERENCES executions (id)
        ON DELETE SET NULL
) ENGINE = InnoDB
  COMMENT = 'Historique des notifications envoyées (V2)';


-- ------------------------------------------------------------
--  30. PARAMETRES
--
--  La configuration générale, modifiable depuis l'interface :
--  durée de rétention des logs, serveur SMTP, délais d'attente
--  Brevo, seuils d'alerte...
--
--  `modifiable = FALSE` protège les paramètres techniques qu'un
--  utilisateur ne doit pas pouvoir changer depuis l'écran.
--
--  La clé est la clé primaire : pas d'identifiant numérique,
--  on accède toujours par le nom du paramètre.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS parametres (
    cle          VARCHAR(80)  NOT NULL,
    valeur       TEXT         NULL,
    type_valeur  ENUM('texte','nombre','booleen','json') NOT NULL DEFAULT 'texte',
    categorie    VARCHAR(50)  NOT NULL DEFAULT 'general',
    libelle      VARCHAR(150) NOT NULL,
    description  VARCHAR(255) NULL,
    chiffre      BOOLEAN      NOT NULL DEFAULT FALSE
                              COMMENT 'TRUE = valeur chiffrée (mot de passe SMTP...)',
    modifiable   BOOLEAN      NOT NULL DEFAULT TRUE,

    updated_by   INT UNSIGNED NULL,
    updated_at   TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
                                       ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (cle),
    KEY idx_parametres_categorie (categorie),

    CONSTRAINT fk_parametres_user
        FOREIGN KEY (updated_by) REFERENCES users (id)
        ON DELETE SET NULL
) ENGINE = InnoDB
  COMMENT = 'Configuration générale de l''application';


-- ------------------------------------------------------------
--  Vérification
-- ------------------------------------------------------------
SELECT COUNT(*) AS Nombre_total_de_tables
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = 'brevo_app';
