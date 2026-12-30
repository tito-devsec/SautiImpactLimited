from uuid import uuid4

from app.common import today
from app.db import engine, execute, one


def test_revocation(c, staff):
    admin = staff(True)["headers"]
    operator = staff()
    headers = operator["headers"]
    url = "/api/v1/admin/staff/" + operator["id"] + "/active?active=false"
    assert c.put(url, headers=headers).status_code == 403
    token = c.post("/api/v1/auth/refresh", headers=headers).json()["access_token"]
    assert c.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert c.put(url, headers=admin).is_success
    assert c.get("/api/v1/auth/me", headers={"Authorization": "Bearer " + token}).status_code == 401
    assert c.get("/api/v1/admin/audit", headers=admin).json()[0]["event"] == "staff_suspended"


def test_database_policy(c, school):
    headers = {**school["matron"], "Idempotency-Key": str(uuid4())}
    r = c.post(
        school["url"] + "/inventory/movements",
        headers=headers,
        json={"kind": "opening", "units": 1, "day": str(today())},
    )
    assert r.is_success
    with engine().connect() as s:
        with s.begin() as tx:
            execute(s, "CREATE ROLE sauti_test_reader NOLOGIN NOBYPASSRLS")
            execute(s, "GRANT SELECT ON movement TO sauti_test_reader")
            execute(s, "SET LOCAL ROLE sauti_test_reader")
            for tenant, total in [(str(uuid4()), 0), (school["id"], 1)]:
                execute(s, "SELECT set_config('app.org',:org,true)", org=tenant)
                assert one(s, "SELECT count(*) n FROM movement")["n"] == total
            tx.rollback()


def test_runtime_privileges(c, school):
    from sqlalchemy.orm import Session

    from app.db import db
    from app.main import app

    # Use the migration owner's connection only to select the runtime role.
    def restricted():
        with Session(engine()) as s, s.begin():
            execute(s, "SET LOCAL ROLE sauti_runtime")
            yield s

    with engine().begin() as connection:
        assert one(
            connection,
            "SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime' AND NOT rolbypassrls AND NOT rolsuper",
        )
        assert not one(
            connection, "SELECT has_table_privilege('sauti_runtime','audit','delete') AS allowed"
        )["allowed"]
    app.dependency_overrides[db] = restricted
    try:
        response = c.post(
            school["url"] + "/inventory/movements",
            headers={**school["matron"], "Idempotency-Key": str(uuid4())},
            json={"kind": "opening", "units": 45, "day": str(today())},
        )
        assert response.status_code == 201, response.text
        assert (
            c.get(school["url"] + "/inventory/balance", headers=school["head"]).json()["stock"]
            == 45
        )
    finally:
        app.dependency_overrides.pop(db)
