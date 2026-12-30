"""Provision an adult operator from a private, trusted terminal."""

import argparse
from getpass import getpass

import pyotp
from sqlalchemy.orm import Session

from .db import engine, one
from .modules.auth import Login, cipher, passwords


def main():
    p = argparse.ArgumentParser()
    p.add_argument("username")
    p.add_argument("--admin", action="store_true")
    args = p.parse_args()
    password = getpass("New password (12-256 characters): ")
    if password != getpass("Repeat password: "):
        raise SystemExit("Passwords differ")
    key = pyotp.random_base32()
    encrypted = cipher().encrypt(key.encode())
    print("Add this secret to the staff member's authenticator in private:", key)
    entry = Login(
        username=args.username, password=password, otp=getpass("Current six-digit code: ")
    )
    if not pyotp.TOTP(key).verify(entry.otp):
        raise SystemExit("Invalid code")
    with Session(engine()) as s, s.begin():
        row = one(
            s,
            """INSERT INTO staff(username,password_hash,otp_secret,admin)
          VALUES(:u,:p,:k,:a) RETURNING id""",
            u=args.username,
            p=passwords.hash(password),
            k=encrypted,
            a=args.admin,
        )
        print("Staff ID", row["id"])


if __name__ == "__main__":
    main()
