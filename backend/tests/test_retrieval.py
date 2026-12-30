from dataclasses import replace
from datetime import date

from app.retrieval import Article, retrieve

today = date(2026, 12, 29)
base = Article(
    "example",
    "Sauti",
    "Kusikilizwa",
    "mainland",
    "under18",
    "11",
    "https://oagmis.oag.go.tz/portal/acts/revised/555/download",
    True,
    today,
)


class Stub:
    def encode(self, texts):
        assert texts == ["query: sauti", "passage: Sauti Kusikilizwa"]
        return [[1, 0], [2, 0]]


def test_before_embedding():
    cards = [
        replace(base, approved=False),
        replace(base, valid_until=date(2025, 1, 1)),
        replace(base, jurisdiction="elsewhere"),
        replace(base, audience="adult"),
        replace(base, section=""),
        base,
    ]
    assert retrieve(
        cards,
        "sauti",
        encoder=Stub(),
        jurisdiction="mainland",
        audience="under18",
        as_of=today,
        threshold=0.5,
    ) == [base]


def test_abstain():
    class Unrelated:
        def encode(self, texts):
            return [[1, 0], [0, 1]]

    assert (
        retrieve(
            [base],
            "other",
            encoder=Unrelated(),
            jurisdiction="mainland",
            audience="under18",
            as_of=today,
            threshold=0.5,
        )
        == []
    )
