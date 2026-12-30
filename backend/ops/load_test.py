"""Modest, bounded local smoke load; no traffic to a deployed or third-party system."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from statistics import quantiles
from time import perf_counter

import httpx
from dast import local_url


def run(base, requests=120, workers=8):
    if not 1 <= requests <= 1000 or not 1 <= workers <= 20:
        raise ValueError("Bounded test limits exceeded")
    paths = ["/health", "/ready", "/api/v1/public/impact"]
    with httpx.Client(
        base_url=local_url(base),
        timeout=10,
        trust_env=False,
        limits=httpx.Limits(max_connections=workers),
    ) as c:

        def hit(i):
            start = perf_counter()
            r = c.get(paths[i % len(paths)])
            return (r.status_code, (perf_counter() - start) * 1000)

        start = perf_counter()
        with ThreadPoolExecutor(max_workers=workers) as pool:
            result = list(pool.map(hit, range(requests)))
        seconds = perf_counter() - start
    failures = sum(code != 200 for code, _ in result)
    latency = [ms for _, ms in result]
    p95 = quantiles(latency, n=20)[-1] if len(latency) > 1 else latency[0]
    print(
        f"requests={requests} concurrency={workers} failures={failures} p95_ms={p95:.1f} requests_per_second={requests / seconds:.1f}"
    )
    if failures or p95 > 5000:
        raise SystemExit("Smoke load gate failed")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--base", default="http://127.0.0.1:8000")
    p.add_argument("--requests", type=int, default=120)
    p.add_argument("--workers", type=int, default=8)
    args = p.parse_args()
    run(args.base, args.requests, args.workers)
