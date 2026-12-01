CREATE TABLE beam_projections (
    attempt_id bigint NOT NULL REFERENCES fit_attempts(id),
    stage text NOT NULL CHECK (stage IN ('baseline', 'trial')),
    core_ratio double precision NOT NULL CHECK (core_ratio BETWEEN 0 AND 1),
    halo_ratio double precision NOT NULL CHECK (halo_ratio BETWEEN 0 AND 1),
    leak_ratio double precision NOT NULL CHECK (leak_ratio BETWEEN 0 AND 1),
    relative_error double precision NOT NULL CHECK (relative_error >= 0),
    central_flux double precision NOT NULL CHECK (central_flux >= 0),
    center_offset_cells double precision NOT NULL CHECK (center_offset_cells >= 0),
    PRIMARY KEY (attempt_id, stage)
);

CREATE TABLE bench_witnesses (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    trial_id bigint NOT NULL,
    attempt_id bigint NOT NULL,
    witness_id bigint NOT NULL REFERENCES users(id),
    pixels double precision[] NOT NULL CHECK (cardinality(pixels) = 81),
    central_flux double precision NOT NULL CHECK (central_flux >= 0),
    outer_ratio double precision NOT NULL CHECK (outer_ratio BETWEEN 0 AND 1),
    center_delta_cells double precision NOT NULL CHECK (center_delta_cells >= 0),
    state text NOT NULL CHECK (state IN ('discrepancy', 'confirmed')),
    reason text NOT NULL,
    FOREIGN KEY (attempt_id, trial_id) REFERENCES fit_attempts(id, trial_id)
);
CREATE UNIQUE INDEX one_confirmed_witness ON bench_witnesses(trial_id) WHERE state='confirmed';
