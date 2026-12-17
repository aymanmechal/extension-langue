-- Schéma complet, exécuté une seule fois, à la création du volume.
-- La raison de chaque contrainte est dans docs/donnees.md.

CREATE TABLE langues (
    code text CONSTRAINT langues_pk PRIMARY KEY,
    nom  text NOT NULL
);

INSERT INTO langues (code, nom) VALUES ('en', 'anglais'), ('es', 'espagnol');

-- F01 : compte et niveau

CREATE TABLE utilisateurs (
    id                bigint GENERATED ALWAYS AS IDENTITY CONSTRAINT utilisateurs_pk PRIMARY KEY,
    email             text NOT NULL
        CONSTRAINT utilisateurs_email_unique UNIQUE
        CONSTRAINT utilisateurs_email_minuscules CHECK (email = lower(email)),
    mot_de_passe_hash text NOT NULL,
    cree_le           timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE sessions (
    jeton_hash     bytea CONSTRAINT sessions_pk PRIMARY KEY,
    utilisateur_id bigint NOT NULL
        CONSTRAINT sessions_utilisateur_fk REFERENCES utilisateurs (id) ON DELETE CASCADE,
    expire_le      timestamptz NOT NULL
);

CREATE TABLE niveaux (
    utilisateur_id bigint NOT NULL
        CONSTRAINT niveaux_utilisateur_fk REFERENCES utilisateurs (id) ON DELETE CASCADE,
    langue         text NOT NULL
        CONSTRAINT niveaux_langue_fk REFERENCES langues (code) ON DELETE RESTRICT,
    niveau         text NOT NULL
        CONSTRAINT niveaux_niveau_valide CHECK (niveau IN ('A1', 'A2', 'B1', 'B2', 'C1')),
    CONSTRAINT niveaux_pk PRIMARY KEY (utilisateur_id, langue)
);

-- F03 : mots enregistrés

-- Partagés entre les utilisateurs : rien de personnel ici.
CREATE TABLE mots (
    id     bigint GENERATED ALWAYS AS IDENTITY CONSTRAINT mots_pk PRIMARY KEY,
    langue text NOT NULL
        CONSTRAINT mots_langue_fk REFERENCES langues (code) ON DELETE RESTRICT,
    lemme  text NOT NULL
        CONSTRAINT mots_lemme_valide CHECK (lemme <> '' AND lemme = lower(lemme)),
    CONSTRAINT mots_langue_lemme_unique UNIQUE (langue, lemme)
);

-- F05 : pages apprises

CREATE TABLE pages (
    id             bigint GENERATED ALWAYS AS IDENTITY CONSTRAINT pages_pk PRIMARY KEY,
    utilisateur_id bigint NOT NULL
        CONSTRAINT pages_utilisateur_fk REFERENCES utilisateurs (id) ON DELETE CASCADE,
    url            text NOT NULL,
    titre          text NOT NULL,
    langue         text NOT NULL
        CONSTRAINT pages_langue_fk REFERENCES langues (code) ON DELETE RESTRICT,
    apprise_le     timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT pages_utilisateur_url_unique UNIQUE (utilisateur_id, url),
    -- Cible de la clé étrangère composite de mots_utilisateur.
    CONSTRAINT pages_id_utilisateur_unique UNIQUE (id, utilisateur_id)
);

-- F03 : lien entre un utilisateur et un mot

CREATE TABLE mots_utilisateur (
    utilisateur_id     bigint NOT NULL
        CONSTRAINT mots_utilisateur_utilisateur_fk REFERENCES utilisateurs (id) ON DELETE CASCADE,
    mot_id             bigint NOT NULL
        CONSTRAINT mots_utilisateur_mot_fk REFERENCES mots (id) ON DELETE RESTRICT,
    page_id            bigint,
    statut             text NOT NULL
        CONSTRAINT mots_utilisateur_statut_valide CHECK (statut IN ('a_apprendre', 'connu')),
    traduction         text,
    phrase             text,
    etape              smallint NOT NULL DEFAULT 0
        CONSTRAINT mots_utilisateur_etape_valide CHECK (etape BETWEEN 0 AND 5),
    prochaine_revision date,
    -- F13 : rempli quand une révision ou une réponse au quiz réussit (mot acquis).
    acquis_le          timestamptz,
    CONSTRAINT mots_utilisateur_pk PRIMARY KEY (utilisateur_id, mot_id),
    -- Avec utilisateur_id : impossible de rattacher son mot à la page d'un autre.
    CONSTRAINT mots_utilisateur_page_fk FOREIGN KEY (page_id, utilisateur_id)
        REFERENCES pages (id, utilisateur_id) ON DELETE SET NULL (page_id),
    CONSTRAINT mots_utilisateur_traduction_si_a_apprendre
        CHECK (statut <> 'a_apprendre' OR traduction IS NOT NULL),
    CONSTRAINT mots_utilisateur_revision_si_a_apprendre
        CHECK ((statut = 'a_apprendre') = (prochaine_revision IS NOT NULL)),
    CONSTRAINT mots_utilisateur_acquis_si_connu
        CHECK (acquis_le IS NULL OR statut = 'connu')
);

-- F06 : historique des révisions

CREATE TABLE revisions (
    id             bigint GENERATED ALWAYS AS IDENTITY CONSTRAINT revisions_pk PRIMARY KEY,
    utilisateur_id bigint NOT NULL,
    mot_id         bigint NOT NULL,
    reussie        boolean NOT NULL,
    faite_le       timestamptz NOT NULL DEFAULT now(),
    -- On ne révise qu'un mot qu'on a soi-même enregistré.
    CONSTRAINT revisions_mot_utilisateur_fk FOREIGN KEY (utilisateur_id, mot_id)
        REFERENCES mots_utilisateur (utilisateur_id, mot_id) ON DELETE CASCADE
);

-- F09 : parties de quiz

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
