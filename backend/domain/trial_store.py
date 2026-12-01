from core.errors import DomainError


def get(conn, trial_id, *, lock=False):
    query = "SELECT * FROM fit_trials WHERE id=%s" + (" FOR UPDATE" if lock else "")
    row = conn.execute(query, (trial_id,)).fetchone()
    if row is None:
        raise DomainError(404, "Fitting trial not found")
    return row


def active_for_lamp(conn, lamp_id):
    return conn.execute(
        "SELECT id FROM fit_trials WHERE lamp_id=%s AND state NOT IN ('paired','returned')",
        (lamp_id,),
    ).fetchone()


def create(conn, lamp_id, spare_id, baseline_id, operator):
    return conn.execute(
        "INSERT INTO fit_trials(lamp_id,spare_id,baseline_id,operator_id) VALUES (%s,%s,%s,%s) RETURNING *",
        (lamp_id, spare_id, baseline_id, operator),
    ).fetchone()


def change(conn, trial_id, state):
    return conn.execute("UPDATE fit_trials SET state=%s WHERE id=%s RETURNING *", (state, trial_id)).fetchone()


def recent_attempt(conn, trial_id):
    return conn.execute(
        "SELECT a.*,j.status AS job_status FROM fit_attempts a JOIN jobs j ON j.id=a.job_id "
        "WHERE a.trial_id=%s ORDER BY a.id DESC LIMIT 1",
        (trial_id,),
    ).fetchone()


def accepted_attempt(conn, trial_id):
    return conn.execute(
        "SELECT a.*,j.status AS job_status FROM fit_attempts a JOIN jobs j ON j.id=a.job_id "
        "WHERE a.trial_id=%s AND a.state='accepted' ORDER BY a.id DESC LIMIT 1",
        (trial_id,),
    ).fetchone()


def proof_list(conn, trial_id):
    return conn.execute(
        "SELECT w.id,w.attempt_id,w.job_id,w.witness_id,w.detent_deg,w.core_ratio,w.halo_ratio,w.leak_ratio,"
        "w.relative_error,w.central_flux,w.outer_ratio,w.center_offset_cells,w.center_delta_cells,"
        "w.state,w.reason,j.status AS job_status "
        "FROM witness_exposures w LEFT JOIN jobs j ON j.id=w.job_id "
        "WHERE w.trial_id=%s ORDER BY w.id",
        (trial_id,),
    ).fetchall()
