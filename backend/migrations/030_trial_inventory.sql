CREATE TABLE fit_trials (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    lamp_id bigint NOT NULL REFERENCES lamps(id),
    spare_id bigint NOT NULL REFERENCES optical_spares(id),
    baseline_id bigint NOT NULL,
    operator_id bigint NOT NULL REFERENCES users(id),
    state text NOT NULL DEFAULT 'reserved'
        CHECK (state IN ('reserved', 'measuring', 'reseat', 'ready', 'paired', 'returned')),
    FOREIGN KEY (baseline_id, lamp_id) REFERENCES lamp_baselines(id, lamp_id)
);
CREATE UNIQUE INDEX active_lamp_fit ON fit_trials(lamp_id) WHERE state NOT IN ('paired', 'returned');
CREATE UNIQUE INDEX active_spare_fit ON fit_trials(spare_id) WHERE state NOT IN ('paired', 'returned');

CREATE TABLE fit_attempts (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    trial_id bigint NOT NULL REFERENCES fit_trials(id),
    job_id bigint NOT NULL UNIQUE REFERENCES jobs(id),
    detent_deg integer NOT NULL CHECK (detent_deg IN (0,45,90,135,180,225,270,315)),
    pixels double precision[] NOT NULL CHECK (cardinality(pixels) = 81),
    reference_ids bigint[] NOT NULL CHECK (cardinality(reference_ids) >= 12),
    state text NOT NULL DEFAULT 'queued' CHECK (state IN ('queued', 'accepted', 'rejected')),
    decision_reason text,
    UNIQUE (id, trial_id)
);
