"""Cheap regex pre-filter for sentences resembling Trungpa's pattern:

  [casual concession opener] + [acceptance of conclusion] + [precision-flavored coda]

We score each sentence on three independent signals and keep anything with >= 1 hit.
"""
import json
import re
import sys
from pathlib import Path


OPENER = re.compile(
    r"^\s*(?:Well|So|Now|I mean|Of course|Indeed|Naturally|Anyway|Anyhow)\b[\s,]",
    re.IGNORECASE,
)

ACCEPTANCE = re.compile(
    r"\b("
    r"(?:that|this|it)\s+is\s+what\s+(?:it|that|this)\s+is"
    r"|that(?:'s| is)\s+(?:the\s+way|how|just\s+how)\s+it\s+is"
    r"|that(?:'s| is)\s+just\s+it"
    r"|there\s+(?:it|you)\s+(?:are|have\s+it|is)"
    r"|so\s+it\s+is"
    r")\b",
    re.IGNORECASE,
)

# Precision-flavored coda: short adverbial or bare adjective used adverbially,
# at or near the end of the sentence.
CODA = re.compile(
    r",?\s*(?:in\s+fact|exact|exactly|precisely|in\s+truth|in\s+essence|"
    r"complete|completely|simply|just\s+so|truly|in\s+reality)\.?\s*$",
    re.IGNORECASE,
)


def score(text: str) -> tuple[int, list[str]]:
    hits = []
    if OPENER.search(text):
        hits.append("opener")
    if ACCEPTANCE.search(text):
        hits.append("acceptance")
    if CODA.search(text):
        hits.append("coda")
    return len(hits), hits


def main(in_path: str, out_path: str, min_hits: int = 1) -> None:
    out = Path(out_path).open("w")
    kept = 0
    total = 0
    for line in Path(in_path).open():
        total += 1
        rec = json.loads(line)
        n, hits = score(rec["text"])
        if n >= min_hits:
            rec["hits"] = hits
            rec["score"] = n
            out.write(json.dumps(rec) + "\n")
            kept += 1
    out.close()
    print(f"kept {kept}/{total} sentences (min_hits={min_hits})", file=sys.stderr)


if __name__ == "__main__":
    in_p = sys.argv[1] if len(sys.argv) > 1 else "sentences.jsonl"
    out_p = sys.argv[2] if len(sys.argv) > 2 else "candidates.jsonl"
    min_hits = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    main(in_p, out_p, min_hits)
