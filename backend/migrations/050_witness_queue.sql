CREATE TABLE witness_exposures (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    trial_id bigint NOT NULL,
    attempt_id bigint NOT NULL,
    witness_id bigint NOT NULL REFERENCES users(id),
    detent_deg integer NOT NULL CHECK (detent_deg IN (0,45,90,135,180,225,270,315)),
    pixels double precision[] NOT NULL CHECK (cardinality(pixels) = 81),
    job_id bigint UNIQUE REFERENCES jobs(id),
    state text NOT NULL DEFAULT 'queued'
        CHECK (state IN ('queued', 'confirmed', 'discrepancy', 'discarded')),
    core_ratio double precision CHECK (core_ratio BETWEEN 0 AND 1),
    halo_ratio double precision CHECK (halo_ratio BETWEEN 0 AND 1),
    leak_ratio double precision CHECK (leak_ratio BETWEEN 0 AND 1),
    relative_error double precision CHECK (relative_error >= 0),
    central_flux double precision CHECK (central_flux >= 0),
    outer_ratio double precision CHECK (outer_ratio BETWEEN 0 AND 1),
    center_offset_cells double precision CHECK (center_offset_cells >= 0),
    center_delta_cells double precision CHECK (center_delta_cells >= 0),
    reason text,
    created_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (attempt_id, trial_id) REFERENCES fit_attempts(id, trial_id)
);
CREATE UNIQUE INDEX one_confirmed_witness_exposure ON witness_exposures(trial_id) WHERE state = 'confirmed';
CREATE INDEX witness_exposures_trial ON witness_exposures(trial_id, id);
