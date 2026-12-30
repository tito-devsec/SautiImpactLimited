from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import Field

from ..common import DB, OK, Input, audit, require
from ..db import execute, one, rows
from .auth import Admin, User

router = APIRouter(prefix="/api/v1/organizations", tags=["Organizations"])
Role = Literal["head", "matron", "teacher", "safeguarding", "coordinator"]


class Organization(Input):
    kind: Literal["school", "ngo"]
    name: str = Field(min_length=2, max_length=120)
    district: str = Field(min_length=2, max_length=80)
    mode: Literal["boarding", "day", "mixed"] | None = None


class Info(Organization):
    id: UUID
    verified: bool


class Accessible(Info):
    role: Role | None


class Member(Input):
    staff_id: UUID
    role: Role


class Scope(Member):
    org: UUID


def access(*roles):
    def resolve(org_id: UUID, user: User, s: DB) -> Scope:
        r = one(
            s,
            """SELECT org,staff_id,role FROM membership m JOIN organization o ON m.org=o.id
             WHERE org=:org AND staff_id=:u AND o.verified""",
            org=org_id,
            u=user.id,
        )
        require(r, 404, "organization_not_found")
        require(r["role"] in roles, 403, "role_required")
        execute(s, "SELECT set_config('app.org',:org,true)", org=str(org_id))
        return Scope(**r)

    return resolve


Head = Annotated[Scope, Depends(access("head"))]
Matron = Annotated[Scope, Depends(access("matron"))]
Educator = Annotated[Scope, Depends(access("teacher", "head"))]
Coordinator = Annotated[Scope, Depends(access("coordinator"))]
School = Annotated[Scope, Depends(access("head", "matron", "teacher", "safeguarding"))]


@router.post("", status_code=201)
def register(body: Organization, s: DB, user: Admin) -> Info:
    require((body.kind == "school") == bool(body.mode), 422, "school_mode_required")
    r = one(
        s,
        "INSERT INTO organization(name,kind,district,mode) VALUES(:name,:kind,:district,:mode) RETURNING *",
        **body.model_dump(),
    )
    audit(s, user.id, "organization_created", r["id"])
    return Info(**r)


@router.get("")
def organizations(s: DB, user: User) -> list[Accessible]:
    return rows(
        s,
        """SELECT o.*,(SELECT role FROM membership WHERE org=o.id AND staff_id=:u) role FROM organization o
      WHERE :admin OR EXISTS(SELECT 1 FROM membership m WHERE m.org=o.id AND m.staff_id=:u)
      ORDER BY o.name,o.id""",
        admin=user.admin,
        u=user.id,
    )


@router.put("/{org_id}/verification")
def verify(org_id: UUID, verified: bool, s: DB, user: Admin) -> OK:
    changed = execute(s, "UPDATE organization SET verified=:v WHERE id=:id", v=verified, id=org_id)
    require(changed.rowcount, 404, "organization_not_found")
    audit(s, user.id, "verified" if verified else "suspended", org_id)
    return OK()


@router.put("/{org_id}/members")
def assign(org_id: UUID, body: Member, s: DB, user: Admin) -> OK:
    org = one(s, "SELECT kind FROM organization WHERE id=:id", id=org_id)
    require(org, 404, "organization_not_found")
    require((org["kind"] == "ngo") == (body.role == "coordinator"), 422, "invalid_role")
    require(
        not one(s, "SELECT 1 FROM stakeholder WHERE account=:u", u=body.staff_id),
        403,
        "stakeholder_only",
    )
    require(body.staff_id != user.id, 403, "self_assignment")
    execute(
        s,
        """INSERT INTO membership(org,staff_id,role) VALUES(:org,:staff_id,:role)
    ON CONFLICT(org,staff_id) DO UPDATE SET role=excluded.role""",
        org=org_id,
        **body.model_dump(),
    )
    audit(s, user.id, "role_" + body.role, body.staff_id)
    return OK()


@router.delete("/{org_id}/members/{staff_id}")
def remove(org_id: UUID, staff_id: UUID, s: DB, user: Admin) -> OK:
    execute(s, "DELETE FROM membership WHERE org=:o AND staff_id=:u", o=org_id, u=staff_id)
    audit(s, user.id, "membership_removed", staff_id)
    return OK()
