CREATE TABLE lamps (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    asset_code text NOT NULL UNIQUE,
    seat_diameter_mm double precision NOT NULL CHECK (seat_diameter_mm BETWEEN 8 AND 100),
    well_depth_mm double precision NOT NULL CHECK (well_depth_mm BETWEEN 1 AND 40),
    state text NOT NULL DEFAULT 'unpaired' CHECK (state IN ('unpaired', 'paired'))
);

CREATE TABLE optical_spares (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    serial text NOT NULL UNIQUE,
    kind text NOT NULL CHECK (kind IN ('reflector', 'baffle')),
    seat_diameter_mm double precision NOT NULL CHECK (seat_diameter_mm BETWEEN 8 AND 100),
    depth_mm double precision NOT NULL CHECK (depth_mm BETWEEN 0.5 AND 40),
    state text NOT NULL DEFAULT 'stock' CHECK (state IN ('stock', 'reserved', 'paired'))
);
