-- ============================================================
--  07 — DONNÉES INITIALES
--
--  Reprend le contenu de campagnes.py et des 4 fichiers de
--  requêtes, sous forme de données.
--
--  ⚠️  SÉCURITÉ : rien n'est actif après ce script.
--        - les 10 campagnes sont en OFF
--        - la planification est désactivée
--        - aucune clé API Brevo
--        - aucune connexion SQL Server
--      Aucun envoi n'est possible.
--
--  Ce script est ré-exécutable sans dommage (INSERT IGNORE).
--
--  Exécution :
--    python executer.py 07_donnees_initiales.sql
-- ============================================================

USE brevo_app;


-- ============================================================
--  0. AJOUT DE LA COLONNE tag_brevo
--
--  Deux tags coexistent aujourd'hui :
--    - celui écrit dans la BI          (campagnes.py)
--    - celui posé dans l'automation    (interrogé par l'API)
--  Ils ne correspondent pas, d'où des statistiques toujours à 0.
--  On stocke donc les deux. tag_brevo sera rempli plus tard.
-- ============================================================
SET @colonne_existe = (
    SELECT COUNT(*) FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = 'brevo_app'
      AND TABLE_NAME   = 'campagnes'
      AND COLUMN_NAME  = 'tag_brevo'
);

SET @sql = IF(@colonne_existe = 0,
    'ALTER TABLE campagnes
       ADD COLUMN tag_brevo VARCHAR(120) NULL
       COMMENT ''Tag posé dans l''''automation Brevo, pour les statistiques''
       AFTER tag_bi',
    'SELECT ''Colonne tag_brevo déjà présente'' AS Info'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;


-- ============================================================
--  1. LANGUES
-- ============================================================
INSERT IGNORE INTO langues (id, code, libelle_gts, libelle_affichage, actif) VALUES
    (1, 'FR', 'Français', 'Français', TRUE),
    (2, 'EN', 'Anglais',  'English',  TRUE),
    (3, 'ES', 'Espagnol', 'Español',  FALSE);   -- abandonnée


-- ============================================================
--  2. PRODUITS
--
--  Ce sont des identifiants de produit PARENT (Produit.fk_produit).
--  Chaque parent se décline en plusieurs produits réels, un par
--  langue — d'où les mêmes 6 identifiants pour VG_FR et VG_EN.
--
--  Les libellés 1 à 6 sont PROVISOIRES : corrigeables depuis
--  l'interface une fois les vrais noms connus.
-- ============================================================
INSERT IGNORE INTO produits (id, gts_produit_id, libelle, actif) VALUES
    (1, 2034443959300201327, 'Visite guidée — offre 1', TRUE),
    (2, 2034543442880200313, 'Visite guidée — offre 2', TRUE),
    (3, 2034543606870200787, 'Visite guidée — offre 3', TRUE),
    (4, 2034544122310201261, 'Visite guidée — offre 4', TRUE),
    (5, 2034544237880201950, 'Visite guidée — offre 5', TRUE),
    (6, 2034544303540202470, 'Visite guidée — offre 6', TRUE),
    (7, 2331054779690200148, 'Brunch',                  TRUE),
    (8, 2331054882180200392, 'Brunch — 2e étage',       TRUE),
    (9, 2416942240410200422, 'Billet Parvis',           TRUE);


-- ============================================================
--  3. GROUPES DE PRODUITS
--
--  Le groupe « Visites guidées » remplace les 6 identifiants
--  recopiés 4 fois dans les fichiers de requêtes.
-- ============================================================
INSERT IGNORE INTO groupes_produits (id, nom, description, actif) VALUES
    (1, 'Visites guidées', 'Les 6 offres de visite guidée, toutes langues', TRUE),
    (2, 'Brunch',          'Brunch et Brunch 2e étage',                     TRUE);

INSERT IGNORE INTO groupe_produit_items (groupe_produit_id, produit_id) VALUES
    (1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6),   -- Visites guidées
    (2, 7), (2, 8);                                    -- Brunch


-- ============================================================
--  4. CONTACTS DE TEST
--
--  Remplace les UNION ALL écrits en dur dans le SQL.
-- ============================================================
INSERT IGNORE INTO contacts_test (id, nom, prenom, email, telephone, actif) VALUES
    (1, 'Benmouhoub', 'Soufiane', 'sbenmouhoub@toureiffel.paris', '+33753291709', TRUE),
    (2, 'Ouadghiri',  'Othmane',  'oouadghiri@toureiffel.paris',  '+33655986532', TRUE);


-- ============================================================
--  5. CHAMPS EXTRAITS  (le SELECT)
--
--  La langue est enregistrée mais DÉSACTIVÉE : l'attribut
--  LANGUE_CHOISIE n'existe pas dans le compte Brevo. C'est ce
--  qui provoquait le décalage de colonnes à l'import.
-- ============================================================
INSERT IGNORE INTO champs_extraits
    (id, code, libelle, expression_sql, alias, type_donnee, obligatoire, ordre, actif) VALUES
    (1, 'date_visite', 'Date de visite',
        'CONVERT(date, VP.Vp_datedebut)', 'Date_visite', 'date',  FALSE, 10, TRUE),
    (2, 'creneau', 'Créneau horaire',
        'CONVERT(VARCHAR(5), VP.Vp_dhdebut, 108)', 'creneau', 'heure', FALSE, 20, TRUE),
    (3, 'nom', 'Nom',
        'CF.Co_nom', 'Nom', 'texte', FALSE, 30, TRUE),
    (4, 'prenom', 'Prénom',
        'CF.Co_prenom', 'Prenom', 'texte', FALSE, 40, TRUE),
    (5, 'email', 'Email',
        'COR.Co_email', 'Email', 'texte', TRUE, 50, TRUE),
    (6, 'telephone', 'Téléphone mobile',
        'COR.Co_telephonemobile', 'Telephone', 'texte', FALSE, 60, TRUE),
    (7, 'langue', 'Langue du produit',
        'CASE WHEN SUBSTRING(p.Pr_code,7,2)=''FR'' THEN ''Français'' WHEN SUBSTRING(p.Pr_code,7,2)=''EN'' THEN ''Anglais'' WHEN SUBSTRING(p.Pr_code,7,2)=''ES'' THEN ''Espagnol'' END',
        'Langue', 'texte', FALSE, 70, FALSE);   -- désactivé


-- ============================================================
--  6. FORMAT D'IMPORT
--
--  6 colonnes d'en-tête, 6 colonnes de données.
--  L'en-tête ET les lignes sont produits depuis cette même
--  liste : le décalage devient impossible.
-- ============================================================
INSERT IGNORE INTO formats_import (id, nom, description, colonnes, separateur, actif) VALUES
    (1, 'Standard sans langue',
        'DATE_VISITE;CRENEAU_HORAIRE;NOM;PRENOM;EMAIL;SMS',
        '[
          {"alias": "Date_visite", "attribut_brevo": "DATE_VISITE"},
          {"alias": "creneau",     "attribut_brevo": "CRENEAU_HORAIRE"},
          {"alias": "Nom",         "attribut_brevo": "NOM"},
          {"alias": "Prenom",      "attribut_brevo": "PRENOM"},
          {"alias": "Email",       "attribut_brevo": "EMAIL"},
          {"alias": "Telephone",   "attribut_brevo": "SMS"}
        ]',
        ';', TRUE);


-- ============================================================
--  7. CHAMPS FILTRABLES  (le WHERE)
--
--  Liste blanche. L'utilisateur choisit dans cette liste,
--  il n'écrit jamais de SQL. C'est la garantie anti-injection.
--
--  systeme = TRUE : le moteur en dépend, non supprimable.
--
--  C'est ici que tu ajouteras « Montant de la vente » ou
--  « Pays du client » le jour venu — une ligne, aucun code.
-- ============================================================
INSERT IGNORE INTO champs_filtrables
    (id, code, libelle, expression_sql, type_donnee, operateurs_autorises,
     table_source, aide, systeme, ordre, actif) VALUES
    (1, 'produit', 'Produit',
        'p.fk_produit', 'liste', '["DANS","PAS_DANS"]',
        'Produit', 'Identifiant du produit parent dans GTS', TRUE, 10, TRUE),

    (2, 'langue_produit', 'Langue du produit',
        'SUBSTRING(p.Pr_code,7,2)', 'texte', '["EGAL","DIFFERENT","DANS"]',
        'Produit', 'Code langue extrait du code produit (positions 7-8)', TRUE, 20, TRUE),

    (3, 'date_visite', 'Date de visite',
        'VP.Vp_dhdebut', 'date', '["EGAL","SUPERIEUR","INFERIEUR","ENTRE"]',
        'VenteProduit', 'Date et heure de début de la prestation', TRUE, 30, TRUE),

    (4, 'organisme_client', 'Organisme du client',
        'CO.fk_contactorganisme', 'nombre', '["EGAL","DIFFERENT"]',
        'ContactOrganisme', '1827052865180200042 = clients particuliers (B2C)', TRUE, 40, TRUE),

    (5, 'ticket_annule', 'Ticket annulé',
        'VPT.Vp_annule', 'booleen', '["EGAL"]',
        'VenteProduitTicket', '0 = ticket valide', TRUE, 50, TRUE),

    (6, 'seance', 'Séance associée',
        'VP.fk_seance', 'booleen', '["EST_NUL","EST_NON_NUL"]',
        'VenteProduit', 'Écarte les produits sans horaire de séance', TRUE, 60, TRUE);


-- ============================================================
--  8. TEMPLATE SQL
--
--  Le squelette commun aux préparations ET aux remerciements.
--  Un seul template remplace les 4 fichiers de requêtes : seuls
--  les emplacements {{...}} changent d'une campagne à l'autre.
--
--  Changement volontaire par rapport à l'existant : plus de
--  branche ELSE renvoyant une ligne de NULL. Quand personne
--  n'est trouvé, la requête renvoie 0 ligne. C'est ce qui rend
--  le « if nbr_contacts > 1 » du moteur inutile.
-- ============================================================
INSERT IGNORE INTO templates_sql
    (id, nom, description, corps_temp, corps_final, variables, version, actif) VALUES
    (1, 'Standard GTS — visites et séances',
        'Squelette repris des 4 fichiers de requêtes, paramétré',

'DROP TABLE IF EXISTS #TempResult;

SELECT DISTINCT
{{colonnes}}
INTO #TempResult

FROM Vente V WITH (NOLOCK)
LEFT JOIN VenteProduit VP         WITH (NOLOCK) ON VP.fk_vente = V.Ve_id
LEFT JOIN VenteProduitTicket VPT  WITH (NOLOCK) ON VPT.fk_venteproduit = VP.Vp_id
LEFT JOIN Produit p                             ON p.Pr_id = VP.fk_produit
LEFT JOIN Contact CF              WITH (NOLOCK) ON CF.Co_id = V.fk_contactresponsable
LEFT JOIN ContactToCoordonnee CTC WITH (NOLOCK) ON CTC.fk_contact = V.fk_contact
LEFT JOIN Coordonnee COR          WITH (NOLOCK) ON COR.Co_id = CTC.fk_coordonnee
LEFT JOIN ContactOrganisme CO     WITH (NOLOCK) ON CO.Co_id = CF.fk_contactorganisme

WHERE CO.fk_contactorganisme = 1827052865180200042
  AND VPT.Vp_annule = 0
  AND CONVERT(date, VP.Vp_dhdebut) = CONVERT(date, GETDATE() {{decalage}})
  {{filtre_produits}}
  {{filtre_langue}}
  {{filtre_seance}}
  {{bloc_passage}}',

'IF EXISTS (SELECT 1 FROM #TempResult)
BEGIN
    SELECT * FROM #TempResult
    {{contacts_test}}
END',

        '["colonnes","decalage","filtre_produits","filtre_langue","filtre_seance","bloc_passage","contacts_test"]',
        1, TRUE);


-- ============================================================
--  9. TYPES DE CAMPAGNE
--
--  ⭐ Toute la différence entre préparation et remerciement
--     tient dans ces deux lignes.
--
--  Ajouter « Relance J+7 » = une ligne de plus. Aucun code.
-- ============================================================
INSERT IGNORE INTO types_campagne
    (id, code, libelle, description, decalage_jours_defaut,
     exiger_passage_defaut, exiger_seance_defaut,
     format_import_defaut_id, template_sql_defaut_id, couleur, systeme, ordre, actif) VALUES
    (1, 'PREPARATION', 'Préparation',
        'Envoyé la veille de la visite', 1, FALSE, FALSE, 1, 1, '#2563eb', TRUE, 10, TRUE),
    (2, 'REMERCIEMENT', 'Remerciement',
        'Envoyé 2 jours après la visite, si le client est venu', -2, TRUE, FALSE, 1, 1, '#16a34a', TRUE, 20, TRUE);


-- ============================================================
--  10. RÔLES
-- ============================================================
INSERT IGNORE INTO roles (id, code, libelle, description, niveau, systeme) VALUES
    (1, 'admin',     'Administrateur', 'Accès complet, y compris le SQL personnalisé', 100, TRUE),
    (2, 'marketing', 'Marketing',      'Gère les campagnes, sans accès au SQL',         50, TRUE),
    (3, 'lecture',   'Lecture seule',  'Consultation uniquement',                       10, TRUE);


-- ============================================================
--  11. PLANIFICATION
--
--  DÉSACTIVÉE. L'horaire est à confirmer avec la tâche
--  planifiée Windows actuelle.
-- ============================================================
INSERT IGNORE INTO planifications
    (id, nom, description, cron_expression, timezone, actif) VALUES
    (1, 'Quotidien 8h00', 'Tous les jours à 8h00, heure de Paris',
        '0 8 * * *', 'Europe/Paris', FALSE);


-- ============================================================
--  12. COMPTE ET LISTES BREVO
--
--  Le compte est INACTIF et sans clé API : aucun appel possible.
--  La clé sera saisie depuis l'interface, jamais dans un fichier.
-- ============================================================
INSERT IGNORE INTO brevo_comptes (id, nom, description, api_key_chiffree, actif) VALUES
    (1, 'Compte principal', 'À renommer et compléter depuis l''interface', '', FALSE);

INSERT IGNORE INTO brevo_listes (id, brevo_compte_id, list_id_brevo, nom, actif) VALUES
    ( 1, 1,  6, 'Préparation VG FR',            TRUE),
    ( 2, 1,  7, 'Préparation VG EN',            TRUE),
    ( 3, 1,  9, 'Remerciement VG FR',           TRUE),
    ( 4, 1, 10, 'Remerciement VG EN',           TRUE),
    ( 5, 1, 13, 'Préparation générique',        TRUE),
    ( 6, 1, 14, 'Remerciement générique',       TRUE),
    ( 7, 1, 18, 'Préparation Brunch',           TRUE),
    ( 8, 1, 19, 'Remerciement Brunch',          TRUE),
    ( 9, 1, 20, 'Préparation Brunch 2e étage',  TRUE),
    (10, 1, 22, 'Préparation Billet Parvis',    TRUE);


-- ============================================================
--  13. LES 10 CAMPAGNES
--
--  ⚠️  TOUTES EN OFF (actif = FALSE).
--
--  Correction apportée par rapport aux scripts actuels :
--  les campagnes génériques excluent désormais AUSSI les
--  brunchs. Un client brunch ne recevra plus deux emails.
--
--  ordre_execution : les génériques passent en premier (100),
--  les campagnes dédiées ensuite (200).
-- ============================================================
INSERT IGNORE INTO campagnes
    (id, code, nom, description,
     type_campagne_id, brevo_liste_id, langue_id,
     decalage_jours, mode_produits, groupe_produit_id, exiger_passage, exiger_seance,
     format_import_id, template_sql_id, vider_liste_avant, seuil_min_contacts,
     contacts_test_actifs, tag_bi, actif, planification_id, ordre_execution) VALUES

    -- ---------- PRÉPARATION (J-1) ----------
    (1, 'PREP_VG_FR', 'Préparation — Visite guidée FR',
        'Veille de visite, visites guidées en français',
        1, 1, 1, 1, 'INCLURE', 1, FALSE, FALSE, 1, 1, TRUE, 1, TRUE,
        'Campagne_préparation_VG_FR', FALSE, 1, 200),

    (2, 'PREP_VG_EN', 'Préparation — Visite guidée EN',
        'Veille de visite, visites guidées en anglais',
        1, 2, 2, 1, 'INCLURE', 1, FALSE, FALSE, 1, 1, TRUE, 1, TRUE,
        'Campagne_préparation_VG_EN', FALSE, 1, 200),

    (3, 'PREP_GENERIQUE', 'Préparation — Générique',
        'Tous les autres produits avec séance, hors campagnes dédiées',
        1, 5, NULL, 1, 'EXCLURE', 1, FALSE, TRUE, 1, 1, TRUE, 1, TRUE,
        'Campagne_préparation_générique_FR_EN', FALSE, 1, 100),

    (4, 'PREP_BRUNCH', 'Préparation — Brunch',
        'Veille de visite, brunch',
        1, 7, NULL, 1, 'INCLURE', NULL, FALSE, FALSE, 1, 1, TRUE, 1, TRUE,
        'Campagne_préparation_BRUNCH', FALSE, 1, 200),

    (5, 'PREP_BRUNCH_2E', 'Préparation — Brunch 2e étage',
        'Veille de visite, brunch au 2e étage',
        1, 9, NULL, 1, 'INCLURE', NULL, FALSE, FALSE, 1, 1, TRUE, 1, TRUE,
        'Campagne_préparation_BRUNCH_2D_ETAGE', FALSE, 1, 200),

    (6, 'PREP_BILLET_PARVIS', 'Préparation — Billet Parvis',
        'Veille de visite, billet parvis',
        1, 10, NULL, 1, 'INCLURE', NULL, FALSE, FALSE, 1, 1, TRUE, 1, TRUE,
        'Campagne_BILLET_PARVIS', FALSE, 1, 200),

    -- ---------- REMERCIEMENT (J+2) ----------
    (7, 'REM_VG_FR', 'Remerciement — Visite guidée FR',
        '2 jours après la visite, si le client est venu',
        2, 3, 1, -2, 'INCLURE', 1, TRUE, FALSE, 1, 1, TRUE, 1, TRUE,
        'Campagne_remerciements_VG_FR', FALSE, 1, 200),

    (8, 'REM_VG_EN', 'Remerciement — Visite guidée EN',
        '2 jours après la visite, si le client est venu',
        2, 4, 2, -2, 'INCLURE', 1, TRUE, FALSE, 1, 1, TRUE, 1, TRUE,
        'Campagne_remerciements_VG_EN', FALSE, 1, 200),

    (9, 'REM_BRUNCH', 'Remerciement — Brunch',
        'Couvre le brunch et le brunch 2e étage',
        2, 8, NULL, -2, 'INCLURE', 2, TRUE, FALSE, 1, 1, TRUE, 1, TRUE,
        'Campagne_remerciements_brunch_FR_EN', FALSE, 1, 200),

    (10, 'REM_GENERIQUE', 'Remerciement — Générique',
        'Tous les autres produits avec séance, hors campagnes dédiées',
        2, 6, NULL, -2, 'EXCLURE', 1, TRUE, TRUE, 1, 1, TRUE, 1, TRUE,
        'Campagne_remerciements_générique_FR_EN', FALSE, 1, 100);


-- ============================================================
--  14. PRODUITS CIBLÉS PAR CAMPAGNE
--
--  En mode INCLURE : produits visés en plus du groupe.
--  En mode EXCLURE : produits exclus en plus du groupe.
-- ============================================================
INSERT IGNORE INTO campagne_produits (campagne_id, produit_id) VALUES
    -- Campagnes dédiées : le produit visé
    (4, 7),            -- PREP_BRUNCH        -> Brunch
    (5, 8),            -- PREP_BRUNCH_2E     -> Brunch 2e étage
    (6, 9),            -- PREP_BILLET_PARVIS -> Billet Parvis

    -- PREP_GENERIQUE : exclut le groupe VG + ces 3 produits
    (3, 9),            -- Billet Parvis   (déjà exclu aujourd'hui)
    (3, 7),            -- Brunch          (AJOUT : corrige le doublon)
    (3, 8),            -- Brunch 2e étage (AJOUT : corrige le doublon)

    -- REM_GENERIQUE : exclut le groupe VG + les 2 brunchs
    (10, 7),           -- Brunch          (AJOUT : corrige le doublon)
    (10, 8);           -- Brunch 2e étage (AJOUT : corrige le doublon)


-- ============================================================
--  15. CONTACTS DE TEST PAR CAMPAGNE
--
--  Les 2 contacts internes sur les 10 campagnes.
-- ============================================================
INSERT IGNORE INTO campagne_contacts_test (campagne_id, contact_test_id)
SELECT c.id, ct.id
FROM campagnes c
CROSS JOIN contacts_test ct;


-- ============================================================
--  VÉRIFICATION
-- ============================================================
SELECT 'langues' AS Table_remplie, COUNT(*) AS Lignes FROM langues
UNION ALL SELECT 'produits',               COUNT(*) FROM produits
UNION ALL SELECT 'groupes_produits',       COUNT(*) FROM groupes_produits
UNION ALL SELECT 'groupe_produit_items',   COUNT(*) FROM groupe_produit_items
UNION ALL SELECT 'contacts_test',          COUNT(*) FROM contacts_test
UNION ALL SELECT 'champs_extraits',        COUNT(*) FROM champs_extraits
UNION ALL SELECT 'champs_filtrables',      COUNT(*) FROM champs_filtrables
UNION ALL SELECT 'formats_import',         COUNT(*) FROM formats_import
UNION ALL SELECT 'templates_sql',          COUNT(*) FROM templates_sql
UNION ALL SELECT 'types_campagne',         COUNT(*) FROM types_campagne
UNION ALL SELECT 'roles',                  COUNT(*) FROM roles
UNION ALL SELECT 'planifications',         COUNT(*) FROM planifications
UNION ALL SELECT 'brevo_comptes',          COUNT(*) FROM brevo_comptes
UNION ALL SELECT 'brevo_listes',           COUNT(*) FROM brevo_listes
UNION ALL SELECT 'campagnes',              COUNT(*) FROM campagnes
UNION ALL SELECT 'campagne_produits',      COUNT(*) FROM campagne_produits
UNION ALL SELECT 'campagne_contacts_test', COUNT(*) FROM campagne_contacts_test;

-- Contrôle de sécurité : rien ne doit être actif
SELECT
    (SELECT COUNT(*) FROM campagnes      WHERE actif = TRUE) AS Campagnes_actives,
    (SELECT COUNT(*) FROM planifications WHERE actif = TRUE) AS Planifications_actives,
    (SELECT COUNT(*) FROM brevo_comptes  WHERE actif = TRUE) AS Comptes_brevo_actifs,
    (SELECT COUNT(*) FROM connexions_sql WHERE actif = TRUE) AS Connexions_sql_actives;
