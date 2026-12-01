from core.errors import DomainError


def lamps(conn):
    return conn.execute("SELECT * FROM lamps ORDER BY asset_code").fetchall()


def spares(conn):
    return conn.execute("SELECT * FROM optical_spares ORDER BY serial").fetchall()


def add_lamp(conn, body):
    return conn.execute(
        "INSERT INTO lamps(asset_code,seat_diameter_mm,well_depth_mm) VALUES (%s,%s,%s) RETURNING *",
        (body.asset_code, body.seat_diameter_mm, body.well_depth_mm),
    ).fetchone()


def add_spare(conn, body):
    return conn.execute(
        "INSERT INTO optical_spares(serial,kind,seat_diameter_mm,depth_mm) VALUES (%s,%s,%s,%s) RETURNING *",
        (body.serial, body.kind, body.seat_diameter_mm, body.depth_mm),
    ).fetchone()


def lamp(conn, lamp_id):
    row = conn.execute("SELECT * FROM lamps WHERE id=%s FOR UPDATE", (lamp_id,)).fetchone()
    if row is None:
        raise DomainError(404, "Lamp not found")
    return row


def claimable_spare(conn, spare_id, housing):
    row = conn.execute("SELECT * FROM optical_spares WHERE id=%s FOR UPDATE", (spare_id,)).fetchone()
    if row is None:
        raise DomainError(404, "Optical spare not found")
    if row["state"] != "stock":
        raise DomainError(409, "This serialized spare is reserved or already installed")
    if abs(housing["seat_diameter_mm"] - row["seat_diameter_mm"]) > 0.25:
        raise DomainError(409, "Optical spare seat diameter exceeds the lamp fit tolerance")
    if housing["well_depth_mm"] - row["depth_mm"] < 0.35:
        raise DomainError(409, "Optical spare leaves less than 0.35 mm of head clearance")
    return row
