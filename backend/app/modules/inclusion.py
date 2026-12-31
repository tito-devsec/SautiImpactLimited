"""Institutional coordination; never expose individual children to stakeholders."""

from datetime import date, datetime, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from ..common import DB, ID, OK, Count, Input, audit, require, today
from ..db import execute, one, rows
from .auth import Admin, User
from .forecast import Experiment, Review
from .inventory import Key
from .organizations import School, Scope
from .outreach import Partner
from .partners import SUMMARY, Need, Offer, Pledge, commitments, pledge
from .school_access import require_focal, verified_school

router = APIRouter(prefix="/api/v1", tags=["Inclusive access and impact"])


class Community(Input):
    name: str = Field(min_length=2, max_length=100)
    district: str = Field(min_length=2, max_length=80)
    region: str = Field(min_length=2, max_length=80)


class CommunityInfo(Community, ID):
    pass


@router.post("/admin/communities", status_code=201)
def create_community(s: DB, admin: Admin, body: Community) -> ID:
    item = one(
        s,
        """INSERT INTO community(name,district,region) VALUES(:name,:district,:region)
                RETURNING id""",
        **body.model_dump(),
    )
    audit(s, admin.id, "community_registered", item["id"])
    return ID(**item)


class CommunityLink(Input):
    community_id: UUID
    verified: Literal[True]


@router.put("/admin/schools/{school_id}/community")
def link_community(s: DB, admin: Admin, school_id: UUID, body: CommunityLink) -> OK:
    verified_school(s, school_id)
    require(
        one(
            s,
            """SELECT 1 FROM community c JOIN organization o ON o.district=c.district
        WHERE c.id=:i AND o.id=:o""",
            i=body.community_id,
            o=school_id,
        ),
        422,
        "community_not_verified",
    )
    execute(
        s,
        """INSERT INTO school_community(school,community_id,verified_by) VALUES(:o,:i,:u)
        ON CONFLICT(school) DO UPDATE SET community_id=excluded.community_id,verified_by=excluded.verified_by""",
        o=school_id,
        i=body.community_id,
        u=admin.id,
    )
    audit(s, admin.id, "community_verified", school_id)
    return OK()


@router.get("/organizations/{org_id}/community")
def school_community(s: DB, staff: School) -> CommunityInfo | None:
    return one(
        s,
        """SELECT c.* FROM community c JOIN school_community sc ON sc.community_id=c.id
        WHERE sc.school=:o""",
        o=staff.org,
    )


class StakeholderLink(Input):
    organization_id: UUID
    verified_same_organization: Literal[True]


@router.put("/admin/stakeholders/{partner_id}/organization")
def link_partner(s: DB, admin: Admin, partner_id: UUID, body: StakeholderLink) -> OK:
    require(
        one(
            s,
            "SELECT 1 FROM stakeholder WHERE id=:p AND active AND account IS NOT NULL",
            p=partner_id,
        ),
        404,
        "partner_not_found",
    )
    require(
        one(
            s,
            "SELECT 1 FROM organization WHERE id=:o AND verified AND kind='ngo'",
            o=body.organization_id,
        ),
        422,
        "invalid_partner",
    )
    execute(
        s,
        """INSERT INTO stakeholder_organization(partner,org,verified_by) VALUES(:p,:o,:u)
        ON CONFLICT(partner) DO UPDATE SET org=excluded.org,verified_by=excluded.verified_by""",
        p=partner_id,
        o=body.organization_id,
        u=admin.id,
    )
    audit(s, admin.id, "stakeholder_org_linked", partner_id)
    return OK()


@router.delete("/admin/stakeholders/{partner_id}/organization")
def unlink_partner(s: DB, admin: Admin, partner_id: UUID) -> OK:
    execute(s, "DELETE FROM stakeholder_organization WHERE partner=:p", p=partner_id)
    audit(s, admin.id, "stakeholder_org_unlinked", partner_id)
    return OK()


def mapped_org(s, partner):
    r = one(
        s,
        """SELECT o.id FROM stakeholder_organization m JOIN organization o ON o.id=m.org
        WHERE m.partner=:p AND o.verified AND o.kind='ngo'""",
        p=partner,
    )
    return r["id"] if r else None


class Opportunity(Need):
    school_name: str
    district: str
    community_name: str | None
    delivered: int


@router.get("/partner/opportunities")
def opportunities(s: DB, partner: Partner, offset: int = Query(0, ge=0)) -> list[Opportunity]:
    org = mapped_org(s, partner)
    if not org:
        return []
    return rows(
        s,
        """SELECT base.*,o.name school_name,o.district,c.name community_name,
        (SELECT coalesce(sum(p.received),0) FROM pledge p WHERE p.need_id=base.id) delivered
        FROM ("""
        + SUMMARY
        + """) base JOIN need n ON n.id=base.id
        JOIN invitation i ON i.need_id=n.id JOIN organization o ON o.id=n.school
        LEFT JOIN community c ON c.id=n.community_id
        WHERE i.ngo=:o AND o.verified AND n.approved AND NOT n.cancelled AND n.due>=:now
        ORDER BY n.due,n.id LIMIT 50 OFFSET :offset""",
        o=org,
        now=today(),
        offset=offset,
    )


@router.post("/partner/opportunities/{need_id}/pledges", status_code=201)
def offer(s: DB, user: User, partner: Partner, need_id: UUID, body: Offer, key: Key) -> ID:
    org = mapped_org(s, partner)
    require(org, 403, "partner_organization_required")
    # Reuse the existing atomic allocation, invitation checks and idempotency.
    return pledge(s, Scope(org=org, role="coordinator", staff_id=user.id), need_id, body, key)


@router.get("/partner/commitments")
def partner_commitments(s: DB, user: User, partner: Partner) -> list[Pledge]:
    org = mapped_org(s, partner)
    return commitments(s, Scope(org=org, role="coordinator", staff_id=user.id)) if org else []


class Evidence(Input):
    program: Literal["rights", "voice", "access"]
    actual_support_confirmed: Literal[True]


@router.put("/schools/{school_id}/learners/{learner_id}/reach")
def record_reach(s: DB, user: User, school_id: UUID, learner_id: UUID, body: Evidence) -> OK:
    require_focal(s, school_id, user.id)
    require(
        one(
            s,
            """SELECT 1 FROM learner_profile WHERE id=:l AND school=:o AND active
        AND consent_until>=:d""",
            l=learner_id,
            o=school_id,
            d=today(),
        ),
        404,
        "learner_not_found",
    )
    execute(
        s,
        """INSERT INTO reach_evidence(learner_id,program,confirmed_by) VALUES(:l,:p,:u)
        ON CONFLICT DO NOTHING""",
        l=learner_id,
        p=body.program,
        u=user.id,
    )
    audit(s, user.id, "reach_confirmed", learner_id)
    return OK()


@router.delete("/schools/{school_id}/learners/{learner_id}/reach/{program}")
def correct_reach(
    s: DB,
    user: User,
    school_id: UUID,
    learner_id: UUID,
    program: Literal["rights", "voice", "access"],
) -> OK:
    require_focal(s, school_id, user.id)
    execute(
        s,
        """DELETE FROM reach_evidence e USING learner_profile l WHERE e.learner_id=l.id
        AND l.school=:o AND l.id=:l AND e.program=:p""",
        o=school_id,
        l=learner_id,
        p=program,
    )
    audit(s, user.id, "reach_corrected", learner_id)
    return OK()


class ReachCounts(BaseModel):
    children_reached_at_least: int
    schools_reached: int
    communities_reached: int | None


class ReachSnapshot(BaseModel):
    status: Literal["unpublished", "reviewed"]
    counts: ReachCounts | None = None
    published_at: datetime | None = None


def aggregate_reach(s):
    # Only currently consented, verified school enrollment records. Deduplicate across programmes.
    schools = rows(
        s,
        """SELECT l.school,sc.community_id,count(DISTINCT l.id) total
        FROM reach_evidence e JOIN learner_profile l ON l.id=e.learner_id
        JOIN organization o ON o.id=l.school AND o.verified
        LEFT JOIN school_community sc ON sc.school=l.school
        WHERE l.active AND l.consent_until>=:d GROUP BY l.school,sc.community_id""",
        d=today(),
    )
    total = sum(r["total"] for r in schools)
    if (
        len(schools) < 3
        or min(r["total"] for r in schools) < 10
        or max(r["total"] for r in schools) * 2 > total
    ):
        return None
    community = {}
    for r in schools:
        if r["community_id"]:
            community[r["community_id"]] = community.get(r["community_id"], 0) + r["total"]
    return ReachCounts(
        children_reached_at_least=total // 10 * 10,
        schools_reached=len(schools),
        communities_reached=len(community) if len(community) >= 3 else None,
    )


@router.get("/public/reach")
def reach(s: DB) -> ReachSnapshot:
    r = one(
        s,
        """SELECT children_band,schools,communities,published,withdrawn FROM reach_release
                WHERE reviewer IS NOT NULL ORDER BY quarter DESC LIMIT 1""",
    )
    if not r or r["withdrawn"]:
        return ReachSnapshot(status="unpublished")
    return ReachSnapshot(
        status="reviewed",
        published_at=r["published"],
        counts=ReachCounts(
            children_reached_at_least=r["children_band"],
            schools_reached=r["schools"],
            communities_reached=r["communities"],
        ),
    )


@router.post("/admin/reach/drafts", status_code=201)
def draft_reach(s: DB, admin: Admin) -> ID:
    execute(s, "SELECT pg_advisory_xact_lock(734223)")
    counts = aggregate_reach(s)
    require(counts, 409, "disclosure_threshold")
    now = today()
    quarter = now.replace(month=((now.month - 1) // 3) * 3 + 1, day=1)
    prior = one(
        s,
        "SELECT children_band FROM reach_release WHERE reviewer IS NOT NULL ORDER BY quarter DESC LIMIT 1",
    )
    require(
        not prior or counts.children_reached_at_least >= prior["children_band"] + 30,
        409,
        "insufficient_change",
    )
    item = one(
        s,
        """INSERT INTO reach_release(quarter,children_band,schools,communities,creator)
       VALUES(:q,:c,:schools,:m,:u) RETURNING id""",
        q=quarter,
        c=counts.children_reached_at_least,
        schools=counts.schools_reached,
        m=counts.communities_reached,
        u=admin.id,
    )
    audit(s, admin.id, "reach_drafted", item["id"])
    return ID(**item)


@router.post("/admin/reach/drafts/{draft_id}/publish")
def publish_reach(s: DB, admin: Admin, draft_id: UUID) -> OK:
    execute(s, "SELECT pg_advisory_xact_lock(734223)")
    r = one(
        s,
        "SELECT * FROM reach_release WHERE id=:i AND reviewer IS NULL AND NOT withdrawn AND creator<>:u FOR UPDATE",
        i=draft_id,
        u=admin.id,
    )
    require(r, 409, "release_unavailable")
    current = aggregate_reach(s)
    require(
        current
        and (
            current.children_reached_at_least,
            current.schools_reached,
            current.communities_reached,
        )
        == (r["children_band"], r["schools"], r["communities"]),
        409,
        "release_changed",
    )
    execute(
        s,
        "UPDATE reach_release SET reviewer=:u,published=now() WHERE id=:i",
        u=admin.id,
        i=draft_id,
    )
    audit(s, admin.id, "reach_published", draft_id)
    return OK()


@router.delete("/admin/reach/drafts/{draft_id}")
def withdraw_reach(s: DB, admin: Admin, draft_id: UUID) -> OK:
    execute(s, "SELECT pg_advisory_xact_lock(734223)")
    require(
        execute(
            s, "UPDATE reach_release SET withdrawn=true WHERE id=:i AND NOT withdrawn", i=draft_id
        ).rowcount,
        404,
        "release_unavailable",
    )
    audit(s, admin.id, "reach_withdrawn", draft_id)
    return OK()


DailyResource = Literal["braille_materials", "learning_kits", "hygiene_kits"]


class Demand(Input):
    day: date
    units: Count


@router.put("/organizations/{org_id}/resource-demand/{kind}")
def demand(s: DB, staff: School, kind: DailyResource, body: Demand) -> OK:
    require(staff.role in ("head", "matron"), 403, "role_required")
    require(today() - timedelta(days=366) <= body.day <= today(), 422, "invalid_day")
    execute(
        s,
        """INSERT INTO resource_demand(school,kind,day,units,recorded_by)
       VALUES(:o,:k,:day,:units,:u) ON CONFLICT(school,kind,day)
       DO UPDATE SET units=excluded.units,recorded_by=excluded.recorded_by""",
        o=staff.org,
        k=kind,
        u=staff.staff_id,
        **body.model_dump(),
    )
    audit(s, staff.staff_id, "resource_demand_recorded", staff.org)
    return OK()


@router.get("/organizations/{org_id}/resource-demand/{kind}/evaluation")
def resource_evaluation(
    s: DB, staff: School, kind: DailyResource, horizon: int = Query(7, ge=1, le=14)
) -> Experiment | Review:
    from ..model_eval import evaluate

    data = rows(
        s,
        """SELECT day,units FROM resource_demand WHERE school=:o AND kind=:k
       ORDER BY day DESC LIMIT 366""",
        o=staff.org,
        k=kind,
    )
    if not data or data[0]["day"] < today() - timedelta(days=1):
        return Review(state="review", reason="stale_history")
    recent = []
    for i, row in enumerate(data):
        if row["day"] != data[0]["day"] - timedelta(days=i):
            break
        recent.append(row["units"])
    if len(recent) < 56:
        return Review(state="review", reason="incomplete_history")
    if not any(recent):
        return Review(state="review", reason="zero_observed_demand")
    return Experiment(**evaluate(list(reversed(recent)), horizon))
