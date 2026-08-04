CREATE TABLE IF NOT EXISTS vessels (
    mmsi VARCHAR(9) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    latitude FLOAT NOT NULL,
    longitude FLOAT NOT NULL,
    speed_knots FLOAT NOT NULL,
    course_degrees FLOAT NOT NULL,
    vessel_type VARCHAR(64) NOT NULL,
    observed_at VARCHAR(32) NOT NULL,
    updated_at DATETIME NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_vessels_observed_at ON vessels (observed_at);

CREATE TABLE IF NOT EXISTS vessel_observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mmsi VARCHAR(9) NOT NULL,
    name VARCHAR(255) NOT NULL,
    latitude FLOAT NOT NULL,
    longitude FLOAT NOT NULL,
    speed_knots FLOAT NOT NULL,
    course_degrees FLOAT NOT NULL,
    vessel_type VARCHAR(64) NOT NULL,
    observed_at VARCHAR(32) NOT NULL,
    recorded_at DATETIME NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_observations_time_mmsi
    ON vessel_observations (observed_at, mmsi);
CREATE INDEX IF NOT EXISTS ix_observations_mmsi_time
    ON vessel_observations (mmsi, observed_at);
