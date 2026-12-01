from core.errors import DomainError

FIELDS = "core_ratio,halo_ratio,leak_ratio,relative_error,central_flux,center_offset_cells"


def get_attempt(conn, attempt_id):
    row = conn.execute("SELECT * FROM fit_attempts WHERE id=%s", (attempt_id,)).fetchone()
    if row is None:
        raise DomainError(404, "No exposure attempt with this ID")
    return row


def detail(conn, attempt_id):
    row = get_attempt(conn, attempt_id)
    evaluations = conn.execute(
        f"SELECT stage,{FIELDS} FROM beam_projections WHERE attempt_id=%s ORDER BY stage",
        (attempt_id,),
    ).fetchall()
    return {key: val for key, val in row.items() if key != "pixels"} | {
        "projections": {r["stage"]: {k: v for k, v in r.items() if k != "stage"} for r in evaluations},
    }


def save(conn, attempt_id, stage, result):
    conn.execute(
        f"INSERT INTO beam_projections(attempt_id,stage,{FIELDS}) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
        (attempt_id, stage, *(result[key] for key in FIELDS.split(","))),
    )
