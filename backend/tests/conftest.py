import secrets
from uuid import uuid4

import pyotp
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.db import engine, one, settings
from app.main import app
from app.modules.auth import cipher, issue, passwords


@pytest.fixture(scope="session", autouse=True)
def test_database():
    if not (engine().url.database or "").endswith("_test"):
        pytest.exit("Use a disposable database ending in _test")
    settings().encryption_key = SecretStr(Fernet.generate_key().decode())


@pytest.fixture
def c():
    with TestClient(app) as client:
        yield client


@pytest.fixture
def staff():
    def make(admin=False):
        name = "u" + uuid4().hex
        pw = secrets.token_urlsafe(20)
        otp = pyotp.random_base32()
        with engine().begin() as s:
            uid = one(
                s,
                """INSERT INTO staff(username,password_hash,otp_secret,admin)
             VALUES(:n,:p,:k,:a) RETURNING id""",
                n=name,
                p=passwords.hash(pw),
                k=cipher().encrypt(otp.encode()),
                a=admin,
            )["id"]
            token = issue(s, uid).access_token
        return dict(
            id=str(uid),
            headers={"Authorization": "Bearer " + token},
            username=name,
            password=pw,
            secret=otp,
        )

    return make


@pytest.fixture
def org(c, staff):
    a = staff(True)["headers"]

    def create(*roles):
        url = "/api/v1/organizations"
        ngo = roles == ("coordinator",)
        obj = c.post(
            url,
            json={
                "name": uuid4().hex,
                "kind": "ngo" if ngo else "school",
                "district": "Ilala",
                "mode": None if ngo else "mixed",
            },
            headers=a,
        )
        assert obj.status_code == 201, obj.text
        i = obj.json()["id"]
        path = url + "/" + i
        assert c.put(path + "/verification?verified=true", headers=a).status_code == 200
        info = {"id": i, "url": path, "admin": a}
        for role in roles:
            user = staff()
            assert (
                c.put(
                    path + "/members", headers=a, json={"staff_id": user["id"], "role": role}
                ).status_code
                == 200
            )
            info[role] = user["headers"]
        return info

    return create


@pytest.fixture
def school(org):
    return org("head", "matron")
