from core.errors import DomainError

from domain import geometry, stock


def profiles(conn):
    return conn.execute("SELECT * FROM bench_profiles ORDER BY code").fetchall()


def profile(conn, profile_id):
    found = conn.execute("SELECT * FROM bench_profiles WHERE id=%s", (profile_id,)).fetchone()
    if found is None:
        raise DomainError(404, "Bench profile not found")
    return found


def references(conn, profile_id):
    return conn.execute(
        "SELECT id,reference,anchor FROM bench_frames WHERE profile_id=%s ORDER BY id DESC LIMIT 120",
        (profile_id,),
    ).fetchall()


def add_reference(conn, profile_id, exposure):
    geometry.require_exposure(profile(conn, profile_id), exposure)
    return conn.execute(
        "INSERT INTO bench_frames(profile_id,reference,anchor,pixels) VALUES (%s,%s,%s,%s) "
        "RETURNING id,profile_id,reference,anchor",
        (profile_id, exposure.reference, exposure.anchor, exposure.pixels),
    ).fetchone()


def load_reference_frames(conn, ids):
    return conn.execute(
        "SELECT anchor,pixels FROM bench_frames WHERE id=ANY(%s) ORDER BY id", (ids,),
    ).fetchall()


def baseline(conn, baseline_id):
    row = conn.execute("SELECT * FROM lamp_baselines WHERE id=%s", (baseline_id,)).fetchone()
    if row is None:
        raise DomainError(404, "Baseline raster not found")
    return row


def capture_baseline(conn, lamp_id, exposure, actor):
    housing = stock.lamp(conn, lamp_id)
    if housing["state"] != "unpaired":
        raise DomainError(409, "Capture a baseline before fitting and releasing this lamp")
    if conn.execute(
        "SELECT id FROM fit_trials WHERE lamp_id=%s AND state NOT IN ('paired','returned')", (lamp_id,),
    ).fetchone():
        raise DomainError(409, "Return the current fitting before capturing a new baseline")
    geometry.require_exposure(profile(conn, exposure.profile_id), exposure)
    return conn.execute(
        "INSERT INTO lamp_baselines(lamp_id,profile_id,captured_by,pixels) VALUES (%s,%s,%s,%s) RETURNING *",
        (lamp_id, exposure.profile_id, actor, exposure.pixels),
    ).fetchone()
