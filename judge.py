"""Use Claude to judge each candidate sentence against a target form.

Reads candidates.jsonl, writes ranked.jsonl with verdicts and explanations.
Uses prompt caching: the form description is cached so each batch is cheap.

Set ANTHROPIC_API_KEY before running.
"""
import json
import os
import sys
import time
from pathlib import Path

from anthropic import Anthropic

MODEL = "claude-sonnet-4-6"  # cheap, accurate enough for this judgment
BATCH_SIZE = 20

FORM_DESCRIPTION = """\
You are helping locate a specific sentence in a book of Buddhist teachings by
Chögyam Trungpa, a Tibetan teacher whose English had idiosyncratic features
(notably: collapsing adverbs into bare adjectives, e.g. "exact" for "exactly").

The user remembers a sentence with this form:

  [casual concession opener]  e.g. "Well, ...", "So, ...", "I mean..."
  + [acceptance of a just-stated conclusion]
        e.g. "this is what it is", "that's just how it is", "so it is"
  + [precision-flavored coda]
        a short, often-stranded adverbial signaling exactness:
        "in fact", "exact", "exactly", "precisely", "in truth"

The user specifically recalls the coda sounding curt and slightly unidiomatic,
ending the sentence on a precision note. Their best guess at the literal word
was "exact" but it might be "in fact" or similar (the words sound alike).

For each sentence you receive, return a verdict:
  3 = strong match (has all three elements clearly)
  2 = partial match (has the opener+acceptance OR acceptance+coda)
  1 = weak match (has only one element, but it's distinctive)
  0 = not a match

Return STRICT JSON only, an array of {"idx": int, "score": int, "why": str}.
Keep "why" under 20 words. Do not include any prose outside the JSON."""


def make_client() -> Anthropic:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ERROR: set ANTHROPIC_API_KEY before running judge.py")
    return Anthropic()


def judge_batch(client: Anthropic, batch: list[dict]) -> list[dict]:
    user_block = "\n".join(f"[{r['idx']}] {r['text']}" for r in batch)
    resp = client.messages.create(
        model=MODEL,
        max_tokens=2048,
        system=[
            {
                "type": "text",
                "text": FORM_DESCRIPTION,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": f"Judge these sentences:\n\n{user_block}"}],
    )
    raw = resp.content[0].text.strip()
    # Strip optional markdown fences
    if raw.startswith("```"):
        raw = raw.strip("`").lstrip("json").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        print(f"WARN: bad JSON from model: {raw[:200]}", file=sys.stderr)
        return []


def main(in_path: str, out_path: str) -> None:
    client = make_client()
    candidates = [json.loads(l) for l in Path(in_path).open()]
    print(f"judging {len(candidates)} candidates in batches of {BATCH_SIZE}", file=sys.stderr)

    by_idx = {c["idx"]: c for c in candidates}
    results: list[dict] = []
    for i in range(0, len(candidates), BATCH_SIZE):
        batch = candidates[i : i + BATCH_SIZE]
        verdicts = judge_batch(client, batch)
        for v in verdicts:
            src = by_idx.get(v["idx"])
            if not src:
                continue
            results.append({**src, "llm_score": v["score"], "llm_why": v["why"]})
        print(f"  batch {i // BATCH_SIZE + 1}: judged {len(verdicts)}", file=sys.stderr)
        time.sleep(0.2)

    results.sort(key=lambda r: (-r["llm_score"], r["page"]))
    out = Path(out_path).open("w")
    for r in results:
        out.write(json.dumps(r) + "\n")
    out.close()
    print(f"wrote {len(results)} ranked candidates to {out_path}", file=sys.stderr)
    print("\n=== TOP MATCHES (score >= 2) ===", file=sys.stderr)
    for r in results:
        if r["llm_score"] >= 2:
            print(f"p{r['page']:>3}  [{r['llm_score']}] {r['text']}", file=sys.stderr)
            print(f"      why: {r['llm_why']}", file=sys.stderr)


if __name__ == "__main__":
    in_p = sys.argv[1] if len(sys.argv) > 1 else "candidates.jsonl"
    out_p = sys.argv[2] if len(sys.argv) > 2 else "ranked.jsonl"
    main(in_p, out_p)
