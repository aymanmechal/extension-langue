-- Met à jour une base créée avant le 2026-12-17, sans effacer ses données.
-- Les nouvelles bases n'en ont pas besoin : db/init.sql contient déjà tout.
-- docker compose exec -T db psql -U app -d app -v ON_ERROR_STOP=1 < db/maj/2026-12-17-revisions.sql

CREATE TABLE IF NOT EXISTS revisions (
    id             bigint GENERATED ALWAYS AS IDENTITY CONSTRAINT revisions_pk PRIMARY KEY,
    utilisateur_id bigint NOT NULL,
    mot_id         bigint NOT NULL,
    reussie        boolean NOT NULL,
    faite_le       timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT revisions_mot_utilisateur_fk FOREIGN KEY (utilisateur_id, mot_id)
        REFERENCES mots_utilisateur (utilisateur_id, mot_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS revisions_mot_utilisateur_idx ON revisions (utilisateur_id, mot_id);
