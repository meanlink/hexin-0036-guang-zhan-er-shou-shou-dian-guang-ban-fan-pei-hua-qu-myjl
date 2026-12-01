from core.errors import DomainError
from core.jobs import enqueue

import math

from domain import bench, fit_policy, geometry, nmf, trial_store

TASK = "confirm_witness"
CONFIRMED = "Same-plane exposure confirms the fitted beam"


def review(conn, trial_id):
    """A witness exposure is accepted only for a fitting that has an accepted fitting exposure."""
    trial = trial_store.get(conn, trial_id, lock=True)
    if trial["state"] != "ready":
        raise DomainError(409, "A fitting must have an accepted exposure before independent confirmation")
    accepted = trial_store.accepted_attempt(conn, trial_id)
    if accepted is None:
        raise DomainError(409, "The fitting has no accepted exposure to witness")
    return trial, accepted


def capture(conn, trial_id, exposure, observer):
    trial, accepted = review(conn, trial_id)
    if trial["operator_id"] == observer:
        raise DomainError(409, "The operator who installed the spare cannot witness its fitting")
    if accepted["detent_deg"] != exposure.detent_deg:
        raise DomainError(409, "Witness exposure must use the same detent as the accepted fitting")
    geometry.require_exposure(
        bench.profile(conn, bench.baseline(conn, trial["baseline_id"])["profile_id"]), exposure,
    )

    for row in conn.execute(
        "SELECT w.id FROM witness_exposures w JOIN jobs j ON j.id=w.job_id "
        "WHERE w.trial_id=%s AND w.state='queued' AND j.status='failed'",
        (trial_id,),
    ).fetchall():
        conn.execute(
            "UPDATE witness_exposures SET state='discarded',reason='Bench job failed' WHERE id=%s",
            (row["id"],),
        )

    record = conn.execute(
        "INSERT INTO witness_exposures(trial_id,attempt_id,witness_id,detent_deg,pixels) "
        "VALUES (%s,%s,%s,%s,%s) RETURNING id,trial_id,attempt_id,witness_id,detent_deg,state,created_at",
        (trial_id, accepted["id"], observer, exposure.detent_deg, exposure.pixels),
    ).fetchone()
    job = enqueue(conn, TASK, {"witness_id": record["id"]})
    conn.execute("UPDATE witness_exposures SET job_id=%s WHERE id=%s", (job["id"], record["id"]))
    return {**record, "job_id": job["id"]}


def execute(conn, witness_id):
    record = conn.execute(
        "SELECT * FROM witness_exposures WHERE id=%s FOR UPDATE", (witness_id,),
    ).fetchone()
    if record is None:
        raise DomainError(404, "Witness exposure not found")
    if record["state"] != "queued":
        raise DomainError(409, "This witness exposure has already been scored")
    trial = trial_store.get(conn, record["trial_id"], lock=True)
    if trial["state"] == "returned":
        conn.execute(
            "UPDATE witness_exposures SET state='discarded',"
            "reason='The spare was returned before this witness exposure was scored' WHERE id=%s",
            (witness_id,),
        )
        return detail(conn, witness_id)

    baseline = bench.baseline(conn, trial["baseline_id"])
    dark = bench.profile(conn, baseline["profile_id"])["dark_adu"]
    accepted = conn.execute(
        "SELECT * FROM fit_attempts WHERE id=%s AND trial_id=%s", (record["attempt_id"], trial["id"]),
    ).fetchone()
    recorded = conn.execute(
        "SELECT core_ratio,halo_ratio,leak_ratio,relative_error,central_flux,center_offset_cells "
        "FROM beam_projections WHERE attempt_id=%s AND stage='baseline'", (accepted["id"],),
    ).fetchone()
    if recorded is None:
        raise DomainError(409, "The accepted fitting has no recorded component breakdown")
    model = nmf.learn(bench.load_reference_frames(conn, accepted["reference_ids"]), dark)
    witness_projection = nmf.project(model, geometry.subtract_dark(record["pixels"], dark))
    accepted_pixels = geometry.subtract_dark(accepted["pixels"], dark)
    witness_pixels = geometry.subtract_dark(record["pixels"], dark)
    movement = math.dist(
        geometry.describe(accepted_pixels)["centroid"], geometry.describe(witness_pixels)["centroid"],
    )
    conn.execute(
        "UPDATE witness_exposures SET core_ratio=%s,halo_ratio=%s,leak_ratio=%s,relative_error=%s,"
        "central_flux=%s,outer_ratio=%s,center_offset_cells=%s,center_delta_cells=%s WHERE id=%s",
        (witness_projection["core_ratio"], witness_projection["halo_ratio"], witness_projection["leak_ratio"],
         witness_projection["relative_error"], witness_projection["central_flux"], witness_projection["outer_ratio"],
         witness_projection["center_offset_cells"], movement, witness_id),
    )

    if trial["state"] == "paired":
        conn.execute(
            "UPDATE witness_exposures SET state='discarded',"
            "reason='An earlier witness exposure already signed off this fitting' WHERE id=%s",
            (witness_id,),
        )
    elif trial["state"] != "ready":
        conn.execute(
            "UPDATE witness_exposures SET state='discarded',reason='The fitting no longer accepts a witness exposure' "
            "WHERE id=%s", (witness_id,),
        )
    else:
        problem = fit_policy.judge_witness(
            recorded, witness_projection, accepted_pixels, witness_pixels,
        )
        conn.execute(
            "UPDATE witness_exposures SET state=%s,reason=%s WHERE id=%s",
            ("discrepancy" if problem else "confirmed", problem or CONFIRMED, witness_id),
        )
        if problem is None:
            conn.execute("UPDATE lamps SET state='paired' WHERE id=%s", (trial["lamp_id"],))
            conn.execute("UPDATE optical_spares SET state='paired' WHERE id=%s", (trial["spare_id"],))
            trial_store.change(conn, trial["id"], "paired")
    return detail(conn, witness_id)


def detail(conn, witness_id):
    record = conn.execute(
        "SELECT w.*,j.status AS job_status FROM witness_exposures w LEFT JOIN jobs j ON j.id=w.job_id "
        "WHERE w.id=%s", (witness_id,),
    ).fetchone()
    if record is None:
        raise DomainError(404, "Witness exposure not found")
    result = {key: val for key, val in record.items() if key != "pixels"}
    result["created_at"] = record["created_at"].isoformat()
    return result
