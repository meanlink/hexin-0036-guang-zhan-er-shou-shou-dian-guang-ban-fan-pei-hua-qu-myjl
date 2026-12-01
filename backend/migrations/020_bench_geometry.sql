CREATE TABLE bench_profiles (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code text NOT NULL UNIQUE,
    distance_mm integer NOT NULL CHECK (distance_mm BETWEEN 100 AND 5000),
    cell_mm integer NOT NULL CHECK (cell_mm BETWEEN 5 AND 100),
    dark_adu double precision NOT NULL CHECK (dark_adu BETWEEN 0 AND 100)
);

CREATE TABLE bench_frames (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    profile_id bigint NOT NULL REFERENCES bench_profiles(id),
    reference text NOT NULL UNIQUE,
    anchor text NOT NULL CHECK (anchor IN ('core', 'halo', 'leak')),
    pixels double precision[] NOT NULL CHECK (cardinality(pixels) = 81)
);
CREATE INDEX bench_frames_by_profile ON bench_frames(profile_id, anchor, id);

CREATE TABLE lamp_baselines (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    lamp_id bigint NOT NULL REFERENCES lamps(id),
    profile_id bigint NOT NULL REFERENCES bench_profiles(id),
    captured_by bigint NOT NULL REFERENCES users(id),
    pixels double precision[] NOT NULL CHECK (cardinality(pixels) = 81),
    UNIQUE (id, lamp_id)
);
