"""First-run setup and staff sign-in."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from ...application.school.setup import FirstAdmin, SchoolProfile
from ...container import SchoolServices
from ...domain.school.entities import Staff
from ..dependencies import bearer_token, current_staff, services, setup_allowed
from ..schemas import ChangePasswordIn, LoginIn, SetupIn, school_out, staff_out

router = APIRouter(prefix="/api", tags=["setup and sign-in"])


@router.get("/setup/status")
def setup_status(s: SchoolServices = Depends(services)) -> dict:
    return {"configured": s.setup.is_configured()}


@router.post("/setup", status_code=201, dependencies=[Depends(setup_allowed)])
def run_setup(body: SetupIn, s: SchoolServices = Depends(services)) -> dict:
    school, admin = s.setup.run(SchoolProfile(**body.school.model_dump()), FirstAdmin(**body.admin.model_dump()))
    token, _ = s.auth.login(body.admin.username, body.admin.password)
    return {"school": school_out(school), "staff": staff_out(admin, with_permissions=True), "token": token}


@router.post("/auth/login")
def login(body: LoginIn, s: SchoolServices = Depends(services)) -> dict:
    token, staff = s.auth.login(body.username, body.password)
    return {"token": token, "staff": staff_out(staff, with_permissions=True)}


@router.post("/auth/logout", status_code=204)
def logout(token: str = Depends(bearer_token), s: SchoolServices = Depends(services)) -> None:
    if token:
        s.auth.logout(token)


@router.get("/auth/me")
def me(staff: Staff = Depends(current_staff)) -> dict:
    return staff_out(staff, with_permissions=True)


@router.post("/auth/password", status_code=204)
def change_password(body: ChangePasswordIn, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> None:
    s.auth.change_password(staff, body.current_password, body.new_password)
