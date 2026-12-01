from core.errors import DomainError

from domain import bench, stock, trial_store


def start(conn, lamp_id, request, actor):
    lamp = stock.lamp(conn, lamp_id)
    if lamp["state"] != "unpaired" or trial_store.active_for_lamp(conn, lamp_id) is not None:
        raise DomainError(409, "The lamp already has a paired spare or active fitting")
    baseline = bench.baseline(conn, request.baseline_id)
    if baseline["lamp_id"] != lamp_id:
        raise DomainError(409, "The baseline raster belongs to a different lamp")
    spare = stock.claimable_spare(conn, request.spare_id, lamp)
    trial = trial_store.create(conn, lamp_id, spare["id"], request.baseline_id, actor)
    conn.execute("UPDATE optical_spares SET state='reserved' WHERE id=%s", (spare["id"],))
    return trial


def detail(conn, trial_id):
    trial = trial_store.get(conn, trial_id, lock=True)
    history = conn.execute(
        "SELECT id, job_id, detent_deg, state, decision_reason FROM fit_attempts WHERE trial_id=%s ORDER BY id",
        (trial_id,),
    ).fetchall()
    return {**trial, "attempts": history, "witnesses": trial_store.proof_list(conn, trial_id)}


def abandon(conn, trial_id):
    trial = trial_store.get(conn, trial_id, lock=True)
    if trial["state"] == "returned":
        return trial
    if trial["state"] == "measuring":
        latest = trial_store.recent_attempt(conn, trial_id)
        if latest["job_status"] != "failed":
            raise DomainError(409, "Wait for the active bench exposure before returning its spare")
        conn.execute(
            "UPDATE fit_attempts SET state='rejected',decision_reason='Bench job failed' WHERE id=%s",
            (latest["id"],),
        )
    elif trial["state"] not in {"reserved", "reseat", "ready"}:
        raise DomainError(409, "A paired spare cannot be returned by this fitting trial")
    conn.execute("UPDATE optical_spares SET state='stock' WHERE id=%s", (trial["spare_id"],))
    return trial_store.change(conn, trial_id, "returned")
