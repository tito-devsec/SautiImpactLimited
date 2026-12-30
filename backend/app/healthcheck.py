"""Return a nonzero status when a required job heartbeat is missing or stale."""

import sys

from .db import engine, one, settings


def main():
    name = sys.argv[1] if len(sys.argv) == 2 else "scheduler"
    cfg = settings()
    limits = {
        "scheduler": cfg.scheduler_interval * 3 + 60,
        "sms_worker": cfg.sms_worker_interval * 3 + 60,
    }
    if name not in limits:
        raise SystemExit("Unknown job")
    if name == "sms_worker" and cfg.sms_mode == "disabled":
        return
    with engine().connect() as s:
        row = one(
            s,
            "SELECT last_success>=now()-make_interval(secs=>:limit) fresh FROM job_status WHERE name=:n",
            limit=limits[name],
            n=name,
        )
    if not row or not row["fresh"]:
        raise SystemExit("Job heartbeat missing or stale")


if __name__ == "__main__":
    main()
