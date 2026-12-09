-- AeroSafe : schéma PostgreSQL 16 + PostGIS (exécuté au premier démarrage du conteneur db).
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS utilisateurs (
    id                 SERIAL PRIMARY KEY,
    email              VARCHAR(255) NOT NULL UNIQUE,
    mot_de_passe_hash  VARCHAR(255) NOT NULL,
    role               VARCHAR(20)  NOT NULL DEFAULT 'UTILISATEUR'
                       CHECK (role IN ('UTILISATEUR', 'SUPERVISEUR')),
    date_creation      TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_utilisateurs_email ON utilisateurs (email);

CREATE TABLE IF NOT EXISTS aeronefs (
    icao24        VARCHAR(6) PRIMARY KEY,
    callsign      VARCHAR(16),
    pays_origine  VARCHAR(100),
    derniere_maj  TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ix_aeronefs_callsign ON aeronefs (callsign);
CREATE INDEX IF NOT EXISTS ix_aeronefs_pays_origine ON aeronefs (pays_origine);

CREATE TABLE IF NOT EXISTS observations (
    id               BIGSERIAL PRIMARY KEY,
    icao24           VARCHAR(6) NOT NULL REFERENCES aeronefs (icao24) ON DELETE CASCADE,
    horodatage       TIMESTAMPTZ      NOT NULL,
    latitude         DOUBLE PRECISION NOT NULL,
    longitude        DOUBLE PRECISION NOT NULL,
    -- Colonne PostGIS dérivée de (longitude, latitude) : alimentée automatiquement.
    geom             GEOMETRY(Point, 4326)
                     GENERATED ALWAYS AS (ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)) STORED,
    altitude         DOUBLE PRECISION,
    vitesse          DOUBLE PRECISION,
    cap              DOUBLE PRECISION,
    en_sol           BOOLEAN NOT NULL DEFAULT FALSE,
    time_position    TIMESTAMPTZ,
    dernier_contact  TIMESTAMPTZ
);
-- Index temporel (reconstruction de trajectoire) et spatial (BNF4).
CREATE INDEX IF NOT EXISTS ix_observations_icao24_horodatage ON observations (icao24, horodatage);
CREATE INDEX IF NOT EXISTS ix_observations_horodatage ON observations (horodatage);
CREATE INDEX IF NOT EXISTS ix_observations_geom ON observations USING GIST (geom);

CREATE TABLE IF NOT EXISTS regles_metier (
    code         VARCHAR(5) PRIMARY KEY,
    nom          VARCHAR(120) NOT NULL,
    description  TEXT NOT NULL DEFAULT '',
    seuil        DOUBLE PRECISION NOT NULL CHECK (seuil > 0),
    unite        VARCHAR(16) NOT NULL,
    actif        BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS alertes (
    id               BIGSERIAL PRIMARY KEY,
    icao24           VARCHAR(6) NOT NULL REFERENCES aeronefs (icao24) ON DELETE CASCADE,
    code_regle       VARCHAR(5) NOT NULL REFERENCES regles_metier (code),
    horodatage       TIMESTAMPTZ NOT NULL,
    valeur_observee  DOUBLE PRECISION NOT NULL,
    seuil_applique   DOUBLE PRECISION NOT NULL,
    criticite        VARCHAR(10) NOT NULL DEFAULT 'FAIBLE'
                     CHECK (criticite IN ('FAIBLE', 'MOYEN', 'CRITIQUE')),
    acquittee        BOOLEAN NOT NULL DEFAULT FALSE,
    message          TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_alertes_icao24 ON alertes (icao24);
CREATE INDEX IF NOT EXISTS ix_alertes_horodatage ON alertes (horodatage);
CREATE INDEX IF NOT EXISTS ix_alertes_acquittee ON alertes (acquittee);
CREATE INDEX IF NOT EXISTS ix_alertes_icao24_regle_horodatage ON alertes (icao24, code_regle, horodatage);

-- Règles par défaut (seuils initiaux du cahier des charges, modifiables par le Superviseur).
INSERT INTO regles_metier (code, nom, description, seuil, unite, actif) VALUES
  ('R1', 'Délai trop important depuis le dernier contact', 'Temps écoulé entre l''instant courant et le dernier contact radio.', 300, 's', TRUE),
  ('R2', 'Position devenue trop ancienne', 'Âge de la dernière position GPS connue.', 180, 's', TRUE),
  ('R3', 'Variation importante d''altitude', 'Taux de variation d''altitude entre deux observations.', 25, 'm/s', TRUE),
  ('R4', 'Variation importante de vitesse', 'Accélération (ou décélération) entre deux observations.', 15, 'm/s²', TRUE),
  ('R5', 'Changement important de direction', 'Variation angulaire du cap sur une fenêtre de 30 s maximum.', 45, '°', TRUE)
ON CONFLICT (code) DO NOTHING;
