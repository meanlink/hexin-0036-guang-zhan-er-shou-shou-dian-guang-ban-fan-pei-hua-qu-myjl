from domain.synthetic_optics import frame


def seed(conn):
    with conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO lamps(asset_code,seat_diameter_mm,well_depth_mm) "
            "VALUES (%s,%s,%s) ON CONFLICT (asset_code) DO NOTHING",
            [("LAMP-A17", 24.0, 7.0), ("LAMP-A18", 24.0, 7.2)],
        )
        cursor.executemany(
            "INSERT INTO optical_spares(serial,kind,seat_diameter_mm,depth_mm) "
            "VALUES (%s,%s,%s,%s) ON CONFLICT (serial) DO NOTHING",
            [
                ("CUP-24-B", "reflector", 24.12, 5.4),
                ("CUP-25-K", "reflector", 25.2, 5.1),
                ("RING-24-D", "baffle", 24.0, 6.84),
            ],
        )
    row = conn.execute(
        "INSERT INTO bench_profiles(code,distance_mm,cell_mm,dark_adu) "
        "VALUES ('WALL-850',850,20,2) ON CONFLICT (code) DO NOTHING RETURNING id",
    ).fetchone()
    if row is None:
        return
    items = []
    for k, name in enumerate(("core", "halo", "leak")):
        for i in range(8):
            energy = [15 + (i + 5 * j) % 9 for j in range(3)]
            energy[k] = 700 + 38 * i
            items.append((row["id"], f"BENCH-{name.upper()}-{i+1}", name, frame(energy, 2)))
    with conn.cursor() as cursor:
        cursor.executemany("INSERT INTO bench_frames(profile_id,reference,anchor,pixels) VALUES (%s,%s,%s,%s)", items)
