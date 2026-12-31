"""Resolve a verified adult's workspace in the transaction that creates the session."""

from typing import Literal

from fastapi import APIRouter

from ..common import DB, require
from ..db import one
from . import auth, school_access

router = APIRouter(prefix="/api/v1/auth", tags=["Dashboard access"])


class WorkspaceToken(auth.Token):
    workspace: Literal["guardian", "partner", "school", "coordinator"]


@router.post("/workspace-login")
def workspace_login(s: DB, body: auth.Login | school_access.PortalCredentials) -> WorkspaceToken:
    if isinstance(body, school_access.PortalCredentials):
        token = school_access.portal_login(s, body)
        account = school_access.portal_query(s, token.access_token)
        require(account and account["role"] == "guardian", 401, "invalid_credentials")
        return WorkspaceToken(**token.model_dump(), workspace="guardian")
    return resolve_workspace(s, auth.login(body, s))


def resolve_workspace(s, token):
    row = one(
        s,
        """SELECT CASE
          WHEN EXISTS(SELECT 1 FROM stakeholder WHERE account=u.id AND active) THEN 'partner'
          WHEN EXISTS(SELECT 1 FROM membership m JOIN organization o ON m.org=o.id
            WHERE m.staff_id=u.id AND o.verified AND o.kind='school')
            OR EXISTS(SELECT 1 FROM school_welfare w JOIN organization o ON w.school=o.id
            WHERE w.staff_id=u.id AND o.verified) THEN 'school'
          WHEN EXISTS(SELECT 1 FROM membership m JOIN organization o ON m.org=o.id
            WHERE m.staff_id=u.id AND o.verified AND o.kind='ngo' AND m.role='coordinator')
            THEN 'coordinator'
          END workspace
          FROM staff u JOIN staff_session t ON u.id=t.staff_id
          WHERE t.digest=:key AND u.active AND NOT u.admin""",
        key=auth.digest(token.access_token),
    )
    # HTTP errors roll back the session and consumed OTP step together.
    require(row and row["workspace"], 403, "assignment_required")
    return WorkspaceToken(**token.model_dump(), workspace=row["workspace"])
