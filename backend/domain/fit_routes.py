from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import attempts, projections, trials, witness
from domain.contracts import CandidateInput, TrialInput

router = APIRouter(tags=["Reflector fitting"])


@router.post("/lamps/{lamp_id}/fit-trials", status_code=201)
def start(lamp_id: int, body: TrialInput, user=Depends(allow("operator"))):
    with transaction() as conn:
        return trials.start(conn, lamp_id, body, user["id"])


@router.get("/fit-trials/{trial_id}")
def trial(trial_id: int, _user=Depends(allow())):
    with transaction() as conn:
        return trials.detail(conn, trial_id)


@router.post("/fit-trials/{trial_id}/attempts", status_code=202)
def capture(trial_id: int, body: CandidateInput, user=Depends(allow("operator"))):
    with transaction() as conn:
        return attempts.schedule(conn, trial_id, body, user["id"])


@router.get("/fit-attempts/{attempt_id}")
def read_attempt(attempt_id: int, _user=Depends(allow())):
    with transaction() as conn:
        return projections.detail(conn, attempt_id)


@router.post("/fit-trials/{trial_id}/witness", status_code=202)
def witness_fitting(trial_id: int, body: CandidateInput, user=Depends(allow("admin"))):
    with transaction() as conn:
        return witness.capture(conn, trial_id, body, user["id"])


@router.get("/witnesses/{witness_id}")
def read_witness(witness_id: int, _user=Depends(allow())):
    with transaction() as conn:
        return witness.detail(conn, witness_id)


@router.post("/fit-trials/{trial_id}/return")
def return_spare(trial_id: int, _user=Depends(allow("admin", "operator"))):
    with transaction() as conn:
        return trials.abandon(conn, trial_id)
