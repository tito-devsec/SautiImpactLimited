from uuid import uuid4


def test_skip(c, school):
    url = school["url"] + "/assessments"
    for n, correct, expected in [(40, 26, 35), (0, 0, None)]:
        data = dict(
            batch=str(uuid4()),
            phase="baseline",
            topic="hygiene",
            attempted=n,
            correct=correct,
            skipped=8,
        )
        h = {**school["head"], "Idempotency-Key": str(uuid4())}
        for _ in range(2):
            assert c.post(url, json=data, headers=h).json()["gap_pct"] == expected
    assert len(c.get(url, headers=school["head"]).json()) == 2
