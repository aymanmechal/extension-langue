-- Démonstration : « Apprendre cette page » échoue au 12e mot, rien n'est conservé.
-- Lancer : docker compose exec -T db psql -U app < db/demo/echec_12e_mot.sql

\set ON_ERROR_STOP off
\set QUIET on
\pset footer off

INSERT INTO utilisateurs (email, mot_de_passe_hash)
VALUES ('demo-transaction@exemple.fr', 'x') RETURNING id AS ana \gset

\echo '\nDébut de la transaction : la page, puis 11 mots.'
BEGIN;
INSERT INTO pages (utilisateur_id, url, titre, langue)
VALUES (:ana, 'http://exemple.fr/article', 'Article', 'en') RETURNING id AS page \gset
INSERT INTO mots (langue, lemme) SELECT 'en', 'demo-' || n FROM generate_series(1, 12) n;
INSERT INTO mots_utilisateur
    (utilisateur_id, mot_id, page_id, statut, traduction, prochaine_revision)
SELECT :ana, id, :page, 'a_apprendre', 'traduction', current_date
FROM mots WHERE lemme LIKE 'demo-%' AND lemme <> 'demo-12';

SELECT (SELECT count(*) FROM pages WHERE utilisateur_id = :ana) AS pages,
       (SELECT count(*) FROM mots_utilisateur WHERE utilisateur_id = :ana) AS mots;

\echo '\nLe 12e mot n''a pas de traduction : PostgreSQL le refuse.'
INSERT INTO mots_utilisateur (utilisateur_id, mot_id, page_id, statut, prochaine_revision)
SELECT :ana, id, :page, 'a_apprendre', current_date FROM mots WHERE lemme = 'demo-12';

\echo '\nMême en demandant COMMIT, PostgreSQL annule tout :'
\set QUIET off
COMMIT;
\set QUIET on

SELECT (SELECT count(*) FROM pages WHERE utilisateur_id = :ana) AS pages,
       (SELECT count(*) FROM mots_utilisateur WHERE utilisateur_id = :ana) AS mots,
       (SELECT count(*) FROM mots WHERE lemme LIKE 'demo-%') AS mots_partages;

DELETE FROM utilisateurs WHERE id = :ana;
