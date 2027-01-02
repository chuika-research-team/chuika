"""Initial PostgreSQL schema for football outcome prediction.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2027-01-02
"""

from alembic import op

revision = "0001"
down_revision = "d9a0df10ed5e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(r"""
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TABLE leagues (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(16) NOT NULL UNIQUE,
    name VARCHAR(128) NOT NULL,
    country VARCHAR(64),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE leagues IS 'Справочник футбольных лиг.';

CREATE TABLE teams (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(128) NOT NULL UNIQUE,
    external_mappings JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_teams_external_mappings_gin ON teams USING GIN (external_mappings);
CREATE TRIGGER trg_teams_updated_at BEFORE UPDATE ON teams
FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE teams IS 'Канонический справочник команд и их маппингов на внешние источники.';

CREATE TABLE players (
    id BIGSERIAL PRIMARY KEY,
    external_id VARCHAR(64) UNIQUE,
    name VARCHAR(128) NOT NULL,
    position VARCHAR(32),
    current_team_id BIGINT REFERENCES teams(id) ON DELETE SET NULL,
    latest_market_value BIGINT CHECK (latest_market_value >= 0),
    latest_prematch_rating REAL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_players_current_team ON players (current_team_id);
CREATE TRIGGER trg_players_updated_at BEFORE UPDATE ON players
FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE players IS 'Справочник игроков с актуальной командой, рыночной стоимостью и доматчевым рейтингом.';

CREATE TABLE matches (
    id BIGSERIAL PRIMARY KEY,
    external_id VARCHAR(64) UNIQUE,
    league_id BIGINT NOT NULL REFERENCES leagues(id) ON DELETE RESTRICT,
    season VARCHAR(16) NOT NULL,
    match_date TIMESTAMPTZ NOT NULL,
    home_team_id BIGINT NOT NULL REFERENCES teams(id) ON DELETE RESTRICT,
    away_team_id BIGINT NOT NULL REFERENCES teams(id) ON DELETE RESTRICT,
    home_goals SMALLINT CHECK (home_goals >= 0),
    away_goals SMALLINT CHECK (away_goals >= 0),
    target SMALLINT CHECK (target IN (0, 1)),
    has_lineup BOOLEAN NOT NULL DEFAULT FALSE,
    prematch_features JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_matches_distinct_teams CHECK (home_team_id <> away_team_id)
);
CREATE INDEX idx_matches_league_season_date ON matches (league_id, season, match_date DESC);
CREATE INDEX idx_matches_home_team ON matches (home_team_id);
CREATE INDEX idx_matches_away_team ON matches (away_team_id);
CREATE INDEX idx_matches_trainable ON matches (season, match_date)
WHERE target IS NOT NULL AND has_lineup = TRUE;
CREATE TRIGGER trg_matches_updated_at BEFORE UPDATE ON matches
FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE matches IS 'Матчи, фактические результаты и доматчевые агрегированные признаки для модели.';

CREATE TABLE match_lineups (
    match_id BIGINT NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
    team_id BIGINT NOT NULL REFERENCES teams(id) ON DELETE RESTRICT,
    player_id BIGINT NOT NULL REFERENCES players(id) ON DELETE RESTRICT,
    is_starter BOOLEAN NOT NULL DEFAULT TRUE,
    prematch_rating_avg REAL,
    market_value_at_match BIGINT CHECK (market_value_at_match >= 0),
    PRIMARY KEY (match_id, player_id)
);
CREATE INDEX idx_match_lineups_match_team ON match_lineups (match_id, team_id);
CREATE INDEX idx_match_lineups_player ON match_lineups (player_id);
COMMENT ON TABLE match_lineups IS 'Составы и доматчевые метрики игроков на дату конкретного матча (без post_rating).';

CREATE TABLE ml_models (
    id BIGSERIAL PRIMARY KEY,
    version VARCHAR(64) NOT NULL UNIQUE,
    artifact_path TEXT NOT NULL,
    dag_structure JSONB NOT NULL,
    metrics JSONB NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE UNIQUE INDEX uq_ml_models_single_active ON ml_models (is_active) WHERE is_active = TRUE;
COMMENT ON TABLE ml_models IS 'Реестр версий байесовской сети, структура DAG и метрики качества.';

CREATE TABLE predictions (
    id BIGSERIAL PRIMARY KEY,
    match_id BIGINT REFERENCES matches(id) ON DELETE SET NULL,
    model_id BIGINT NOT NULL REFERENCES ml_models(id) ON DELETE RESTRICT,
    input_features JSONB NOT NULL,
    probability DOUBLE PRECISION NOT NULL CHECK (probability >= 0.0 AND probability <= 1.0),
    predicted_class SMALLINT NOT NULL CHECK (predicted_class IN (0, 1)),
    actual_class SMALLINT CHECK (actual_class IN (0, 1)),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_predictions_match ON predictions (match_id) WHERE match_id IS NOT NULL;
CREATE INDEX idx_predictions_model_created ON predictions (model_id, created_at DESC);
COMMENT ON TABLE predictions IS 'История прогнозов модели и фактические исходы для мониторинга и дообучения.';
""")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS predictions CASCADE")
    op.execute("DROP TABLE IF EXISTS ml_models CASCADE")
    op.execute("DROP TABLE IF EXISTS match_lineups CASCADE")
    op.execute("DROP TABLE IF EXISTS matches CASCADE")
    op.execute("DROP TABLE IF EXISTS players CASCADE")
    op.execute("DROP TABLE IF EXISTS teams CASCADE")
    op.execute("DROP TABLE IF EXISTS leagues CASCADE")
    op.execute("DROP FUNCTION IF EXISTS set_updated_at() CASCADE")
