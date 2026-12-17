-- F09 : ajoute la table des parties de quiz à une base créée avant le 2026-12-17.
-- Une base neuve n'en a pas besoin : db/init.sql contient déjà cette table.
-- Lancer : docker compose exec -T db psql -U app -d app -v ON_ERROR_STOP=1 < db/maj/2026-12-17-parties.sql

BEGIN;

CREATE TABLE parties (
    id             bigint GENERATED ALWAYS AS IDENTITY CONSTRAINT parties_pk PRIMARY KEY,
    utilisateur_id bigint NOT NULL
        CONSTRAINT parties_utilisateur_fk REFERENCES utilisateurs (id) ON DELETE CASCADE,
    langue         text NOT NULL
        CONSTRAINT parties_langue_fk REFERENCES langues (code) ON DELETE RESTRICT,
    nb_questions   smallint NOT NULL
        CONSTRAINT parties_nb_questions_ck CHECK (nb_questions BETWEEN 1 AND 10),
    -- Une question rapporte 30 points au plus : 10, plus un bonus de série plafonné à 20.
    score          integer NOT NULL
        CONSTRAINT parties_score_ck CHECK (score BETWEEN 0 AND 30 * nb_questions),
    jouee_le       timestamptz NOT NULL DEFAULT now()
);

-- Meilleur score d'un utilisateur dans une langue.
CREATE INDEX parties_utilisateur_langue_idx ON parties (utilisateur_id, langue);

COMMIT;
