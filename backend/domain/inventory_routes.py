from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import bench, stock
from domain.contracts import BaselineInput, LampInput, ReferenceInput, SpareInput

router = APIRouter(tags=["Optical stock and bench calibration"])


@router.get("/lamps")
def list_lamps(_user=Depends(allow())):
    with transaction() as conn:
        return stock.lamps(conn)


@router.post("/lamps", status_code=201)
def create_lamp(body: LampInput, _user=Depends(allow("admin"))):
    with transaction() as conn:
        return stock.add_lamp(conn, body)


@router.get("/spares")
def list_spares(_user=Depends(allow())):
    with transaction() as conn:
        return stock.spares(conn)


@router.post("/spares", status_code=201)
def create_spare(body: SpareInput, _user=Depends(allow("admin"))):
    with transaction() as conn:
        return stock.add_spare(conn, body)


@router.get("/bench-profiles")
def profiles(_user=Depends(allow())):
    with transaction() as conn:
        return bench.profiles(conn)


@router.get("/bench-profiles/{profile_id}/references")
def references(profile_id: int, _user=Depends(allow())):
    with transaction() as conn:
        bench.profile(conn, profile_id)
        return bench.references(conn, profile_id)


@router.post("/bench-profiles/{profile_id}/references", status_code=201)
def reference(profile_id: int, body: ReferenceInput, _user=Depends(allow("admin"))):
    with transaction() as conn:
        return bench.add_reference(conn, profile_id, body)


@router.post("/lamps/{lamp_id}/baselines", status_code=201)
def baseline(lamp_id: int, body: BaselineInput, user=Depends(allow("operator"))):
    with transaction() as conn:
        return bench.capture_baseline(conn, lamp_id, body, user["id"])


@router.get("/baselines/{baseline_id}")
def read_baseline(baseline_id: int, _user=Depends(allow())):
    with transaction() as conn:
        return bench.baseline(conn, baseline_id)
