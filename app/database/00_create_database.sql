

CREATE DATABASE IF NOT EXISTS brevo_app
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

-- Utilisateur dédié à l'application (jamais root)
-- Le mot de passe réel est dans app/backend/.env, jamais ici.
CREATE USER IF NOT EXISTS 'brevo_app'@'localhost'
    IDENTIFIED BY 'CHANGE_MOI';

-- Droits limités à cette seule base.
-- DROP et CREATE sont nécessaires pour gérer le schéma et les
-- migrations. En production, on créera un second compte sans ces
-- droits pour l'exécution courante de l'application.
GRANT SELECT, INSERT, UPDATE, DELETE,
      CREATE, ALTER, DROP, INDEX, REFERENCES,
      CREATE TEMPORARY TABLES
    ON brevo_app.*
    TO 'brevo_app'@'localhost';

FLUSH PRIVILEGES;

-- Vérification
SELECT
    SCHEMA_NAME                 AS base,
    DEFAULT_CHARACTER_SET_NAME  AS charset,
    DEFAULT_COLLATION_NAME      AS collation
FROM information_schema.SCHEMATA
WHERE SCHEMA_NAME = 'brevo_app';
