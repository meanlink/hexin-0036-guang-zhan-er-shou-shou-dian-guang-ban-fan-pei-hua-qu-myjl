from collections import Counter

from core.errors import DomainError
from core.jobs import enqueue

from domain import bench, fit_policy, geometry, nmf, projections, trial_store

TASK = "estimate_beam_components"


def schedule(conn, trial_id, exposure, actor):
    trial = trial_store.get(conn, trial_id, lock=True)
    if trial["operator_id"] != actor:
        raise DomainError(403, "The operator who reserved the spare must capture the fitting exposure")
    recent = trial_store.recent_attempt(conn, trial_id)
    if trial["state"] == "measuring" and recent["job_status"] == "failed":
        conn.execute(
            "UPDATE fit_attempts SET state='rejected',decision_reason='Bench job failed' WHERE id=%s",
            (recent["id"],),
        )
    elif trial["state"] not in {"reserved", "reseat"}:
        raise DomainError(409, "This fitting does not accept a new bench exposure now")
    if recent and recent["detent_deg"] == exposure.detent_deg and recent["job_status"] != "failed":
        raise DomainError(409, "Choose a different collet detent for the next re-seat attempt")

    original = bench.baseline(conn, trial["baseline_id"])
    setup = bench.profile(conn, original["profile_id"])
    geometry.require_exposure(setup, exposure)
    references = bench.references(conn, setup["id"])
    count = Counter(row["anchor"] for row in references)
    if any(count[zone] < 4 for zone in nmf.ANCHORS):
        raise DomainError(409, "The bench needs four reference exposures for each of core, halo and leak")

    job = enqueue(conn, TASK, {"trial_id": trial_id})
    attempt = conn.execute(
        "INSERT INTO fit_attempts(trial_id,job_id,detent_deg,pixels,reference_ids) VALUES (%s,%s,%s,%s,%s) "
        "RETURNING id,job_id,detent_deg,state",
        (trial_id, job["id"], exposure.detent_deg, exposure.pixels, [row["id"] for row in references]),
    ).fetchone()
    trial_store.change(conn, trial_id, "measuring")
    return attempt


def execute(conn, trial_id):
    trial = trial_store.get(conn, trial_id, lock=True)
    attempt = trial_store.recent_attempt(conn, trial_id)
    if trial["state"] != "measuring" or attempt is None or attempt["state"] != "queued":
        raise DomainError(409, "This exposure no longer belongs to an active fitting")

    original = bench.baseline(conn, trial["baseline_id"])
    dark = bench.profile(conn, original["profile_id"])["dark_adu"]
    reference = bench.load_reference_frames(conn, attempt["reference_ids"])
    model = nmf.learn(reference, dark)
    baseline = nmf.project(model, geometry.subtract_dark(original["pixels"], dark))
    fitted = nmf.project(model, geometry.subtract_dark(attempt["pixels"], dark))
    projections.save(conn, attempt["id"], "baseline", baseline)
    projections.save(conn, attempt["id"], "trial", fitted)
    problem = fit_policy.evaluate(baseline, fitted)

    conn.execute(
        "UPDATE fit_attempts SET state=%s,decision_reason=%s WHERE id=%s",
        ("rejected" if problem else "accepted", problem, attempt["id"]),
    )
    trial_store.change(conn, trial_id, "reseat" if problem else "ready")
    return projections.detail(conn, attempt["id"])
