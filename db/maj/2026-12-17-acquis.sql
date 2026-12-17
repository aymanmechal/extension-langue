-- F13 : ajoute les mots acquis à une base créée avant le 2026-12-17.
-- Une base neuve n'en a pas besoin : db/init.sql contient déjà cette colonne.
-- Lancer : docker compose exec -T db psql -U app -d app -v ON_ERROR_STOP=1 < db/maj/2026-12-17-acquis.sql

BEGIN;

ALTER TABLE mots_utilisateur
    ADD COLUMN acquis_le timestamptz,
    ADD CONSTRAINT mots_utilisateur_acquis_si_connu
        CHECK (acquis_le IS NULL OR statut = 'connu');

COMMIT;
