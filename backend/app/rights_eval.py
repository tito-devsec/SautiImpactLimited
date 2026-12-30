"""Evaluate approved, age-specific rights retrieval against synthetic/reviewed question labels."""

import argparse
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from .common import today
from .db import engine, rows, settings
from .retrieval import Article, local_encoder, retrieve


class Case(BaseModel):
    locale: Literal["sw", "en"]
    audience: Literal["10-13", "14-17", "18-24"]
    question: str = Field(min_length=2, max_length=120)
    expected_ids: list[str] = Field(max_length=3)


def evaluate(cases, corpus, encoder, threshold):
    if not 1 <= len(cases) <= 1000:
        raise ValueError("Provide 1–1000 reviewed test cases")
    hit = correct_empty = empty_cases = positive_cases = 0
    for c in cases:
        cards = corpus.get((c.locale, c.audience), [])
        expected = set(c.expected_ids)
        if not expected <= {a.key for a in cards}:
            raise ValueError("Expected card unavailable in reviewed cohort")
        got = {
            a.key
            for a in retrieve(
                cards,
                c.question,
                encoder=encoder,
                jurisdiction="TZ",
                audience=c.audience,
                as_of=today(),
                threshold=threshold,
            )
        }
        if expected:
            positive_cases += 1
            hit += int(bool(got & expected))
        else:
            empty_cases += 1
            correct_empty += int(not got)
    return dict(
        cases=len(cases),
        positive_cases=positive_cases,
        recall_at_3=hit / positive_cases if positive_cases else None,
        negative_cases=empty_cases,
        abstention_accuracy=correct_empty / empty_cases if empty_cases else None,
        threshold=threshold,
        auto_promote=False,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cases", type=Path)
    args = p.parse_args()
    cases = [Case.model_validate(x) for x in json.loads(args.cases.read_text())]
    cfg = settings()
    encoder = local_encoder(Path(cfg.rights_model_path), cfg.rights_model_sha256)
    corpus = {}
    with engine().connect() as s:
        for r in rows(
            s,
            "SELECT id,title,body,locale,audience,section,source,valid_until FROM lesson WHERE topic='rights' AND reviewer IS NOT NULL AND valid_until>=:d",
            d=today(),
        ):
            corpus.setdefault((r["locale"], r["audience"]), []).append(
                Article(
                    key=str(r["id"]),
                    title=r["title"],
                    summary=r["body"],
                    jurisdiction="TZ",
                    audience=r["audience"],
                    section=r["section"] or "",
                    source=r["source"],
                    approved=True,
                    valid_until=r["valid_until"],
                )
            )
    print(json.dumps(evaluate(cases, corpus, encoder, cfg.rights_similarity_threshold)))


if __name__ == "__main__":
    main()
