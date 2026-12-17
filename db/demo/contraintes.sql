-- Démonstration : PostgreSQL refuse chaque violation et nomme la contrainte.
-- Lancer : docker compose exec -T db psql -U app < db/demo/contraintes.sql
-- Tout se passe dans une transaction annulée à la fin : rien ne reste en base.

\set ON_ERROR_STOP off
\set ON_ERROR_ROLLBACK on
\set QUIET on
BEGIN;

INSERT INTO utilisateurs (email, mot_de_passe_hash)
VALUES ('demo-ana@exemple.fr', 'x'), ('demo-bob@exemple.fr', 'x');
SELECT id AS ana FROM utilisateurs WHERE email = 'demo-ana@exemple.fr' \gset
SELECT id AS bob FROM utilisateurs WHERE email = 'demo-bob@exemple.fr' \gset
INSERT INTO mots (langue, lemme) VALUES ('en', 'demo') RETURNING id AS mot \gset
INSERT INTO pages (utilisateur_id, url, titre, langue)
VALUES (:bob, 'http://exemple.fr/bob', 'Page de Bob', 'en') RETURNING id AS page_de_bob \gset
INSERT INTO mots_utilisateur (utilisateur_id, mot_id, statut, traduction, prochaine_revision)
VALUES (:ana, :mot, 'a_apprendre', 'démo', current_date);

\echo '\n1. Deux comptes avec le même email'
INSERT INTO utilisateurs (email, mot_de_passe_hash) VALUES ('demo-ana@exemple.fr', 'x');

\echo '\n2. Un niveau qui n''existe pas'
INSERT INTO niveaux (utilisateur_id, langue, niveau) VALUES (:ana, 'en', 'Z9');

\echo '\n3. Le même mot deux fois'
INSERT INTO mots (langue, lemme) VALUES ('en', 'demo');

\echo '\n4. Un mot à apprendre sans traduction'
UPDATE mots_utilisateur SET traduction = NULL WHERE utilisateur_id = :ana;

\echo '\n5. Un mot connu qui garde une date de révision'
UPDATE mots_utilisateur SET statut = 'connu' WHERE utilisateur_id = :ana;

\echo '\n6. Le mot d''Ana rattaché à la page de Bob'
UPDATE mots_utilisateur SET page_id = :page_de_bob WHERE utilisateur_id = :ana;

\echo '\n7. Une partie de quiz de 4 questions à 500 points (F09)'
INSERT INTO parties (utilisateur_id, langue, score, nb_questions) VALUES (:ana, 'en', 500, 4);

ROLLBACK;
\echo '\nFin : tout est annulé.'
