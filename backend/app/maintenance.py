"""Run daily as the restricted runtime role; run the approved retention function."""

from .db import engine, execute


def main():
    with engine().begin() as conn:
        execute(conn, "SELECT public.sauti_retention()")


if __name__ == "__main__":
    main()
