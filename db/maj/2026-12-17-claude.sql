-- F10 : ajoute le cache des traductions, la consommation de Claude et les comptes Claude
-- à une base créée avant le 2026-12-17. Une base neuve n'en a pas besoin : db/init.sql les contient.
-- Lancer : docker compose exec -T db psql -U app -d app -v ON_ERROR_STOP=1 < db/maj/2026-12-17-claude.sql

BEGIN;

-- F10 : cache des traductions, consommation de Claude, clé et budget de chaque utilisateur

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Partagé entre utilisateurs : rien de personnel, seulement la traduction d'un mot dans une phrase.
CREATE TABLE traductions_cache (
    langue      text NOT NULL
        CONSTRAINT traductions_cache_langue_fk REFERENCES langues (code) ON DELETE RESTRICT,
    lemme       text NOT NULL,
    phrase      text NOT NULL,
    traduction  text NOT NULL CONSTRAINT traductions_cache_traduction_non_vide CHECK (traduction <> ''),
    nature      text NOT NULL,
    cree_le     timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT traductions_cache_pk PRIMARY KEY (langue, lemme, phrase)
);

CREATE TABLE consommations_claude (
    id             bigint GENERATED ALWAYS AS IDENTITY CONSTRAINT consommations_claude_pk PRIMARY KEY,
    utilisateur_id bigint NOT NULL
        CONSTRAINT consommations_claude_utilisateur_fk REFERENCES utilisateurs (id) ON DELETE CASCADE,
    modele         text NOT NULL,
    tokens_entree  integer NOT NULL,
    tokens_sortie  integer NOT NULL,
    cout_usd       numeric(14, 8) NOT NULL
        CONSTRAINT consommations_claude_cout_positif CHECK (cout_usd >= 0),
    cree_le        timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT consommations_claude_tokens_positifs CHECK (tokens_entree >= 0 AND tokens_sortie >= 0)
);

CREATE INDEX consommations_claude_utilisateur_date_idx ON consommations_claude (utilisateur_id, cree_le);

-- La clé est chiffrée par pgp_sym_encrypt avec CLE_CHIFFREMENT ; seuls ses 4 derniers caractères restent lisibles.
CREATE TABLE comptes_claude (
    utilisateur_id bigint
        CONSTRAINT comptes_claude_pk PRIMARY KEY
        CONSTRAINT comptes_claude_utilisateur_fk REFERENCES utilisateurs (id) ON DELETE CASCADE,
    budget_usd     numeric(10, 2)
        CONSTRAINT comptes_claude_budget_positif CHECK (budget_usd > 0 AND budget_usd <= 10000),
    cle_chiffree   bytea,
    fin_cle        text CONSTRAINT comptes_claude_fin_cle_4 CHECK (char_length(fin_cle) = 4),
    CONSTRAINT comptes_claude_cle_complete CHECK ((cle_chiffree IS NULL) = (fin_cle IS NULL))
);

COMMIT;
