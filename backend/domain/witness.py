from core.errors import DomainError

from domain import bench, fit_policy, geometry, trial_store


def inspect(conn, trial_id, exposure, observer):
    trial = trial_store.get(conn, trial_id, lock=True)
    if trial["state"] != "ready":
        raise DomainError(409, "A fitting must have an accepted exposure before independent confirmation")
    if trial["operator_id"] == observer:
        raise DomainError(409, "The operator who installed the spare cannot witness its fitting")
    accepted = trial_store.recent_attempt(conn, trial_id)
    if accepted["detent_deg"] != exposure.detent_deg:
        raise DomainError(409, "Witness exposure must use the same detent as the accepted fitting")
    base = bench.baseline(conn, trial["baseline_id"])
    setup = bench.profile(conn, base["profile_id"])
    geometry.require_exposure(setup, exposure)
    fitted = geometry.subtract_dark(accepted["pixels"], setup["dark_adu"])
    repeated = geometry.subtract_dark(exposure.pixels, setup["dark_adu"])
    measured, shift, failure = fit_policy.compare_repeat(fitted, repeated)
    record = conn.execute(
        "INSERT INTO bench_witnesses(trial_id,attempt_id,witness_id,pixels,central_flux,outer_ratio,"
        "center_delta_cells,state,reason) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) "
        "RETURNING id,trial_id,attempt_id,witness_id,central_flux,outer_ratio,center_delta_cells,state,reason",
        (trial_id, accepted["id"], observer, exposure.pixels, measured["central_flux"], measured["outer_ratio"], shift,
         "discrepancy" if failure else "confirmed", failure or "Same-plane exposure confirms the fitted beam"),
    ).fetchone()
    if failure is None:
        conn.execute("UPDATE lamps SET state='paired' WHERE id=%s", (trial["lamp_id"],))
        conn.execute("UPDATE optical_spares SET state='paired' WHERE id=%s", (trial["spare_id"],))
        trial_store.change(conn, trial_id, "paired")
    return record
