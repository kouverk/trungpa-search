"""Extract clean sentences from a PDF, with page numbers preserved.

Output: one JSON line per sentence: {"page": int, "idx": int, "text": str}
"""
import fitz
import json
import re
import sys
from pathlib import Path


def clean_page_text(raw: str) -> str:
    # Join hyphenated line-breaks: "exam-\nple" -> "example"
    text = re.sub(r"-\n(\w)", r"\1", raw)
    # Collapse intra-paragraph newlines into spaces
    text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
    # Squeeze whitespace
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


# Sentence splitter tuned for prose: split on . ! ? followed by whitespace + capital,
# with a small list of abbreviations that should NOT trigger a split.
ABBREV = {"Mr", "Mrs", "Ms", "Dr", "St", "vs", "e.g", "i.e", "etc", "cf", "Fig", "No"}
SPLIT_RE = re.compile(r"(?<=[.!?])[\"')\]]*\s+(?=[A-Z\"'(])")


def split_sentences(text: str) -> list[str]:
    raw_pieces = SPLIT_RE.split(text)
    # Re-merge pieces that ended on an abbreviation
    merged: list[str] = []
    for piece in raw_pieces:
        if merged:
            tail = merged[-1].rstrip().rstrip(".")
            last_word = tail.split()[-1] if tail.split() else ""
            if last_word in ABBREV:
                merged[-1] = merged[-1] + " " + piece
                continue
        merged.append(piece)
    return [s.strip() for s in merged if s.strip()]


def main(pdf_path: str, out_path: str) -> None:
    doc = fitz.open(pdf_path)
    out = Path(out_path).open("w")
    idx = 0
    for page_num, page in enumerate(doc, start=1):
        cleaned = clean_page_text(page.get_text())
        for sent in split_sentences(cleaned):
            out.write(json.dumps({"page": page_num, "idx": idx, "text": sent}) + "\n")
            idx += 1
    out.close()
    print(f"wrote {idx} sentences to {out_path}", file=sys.stderr)


if __name__ == "__main__":
    pdf = sys.argv[1] if len(sys.argv) > 1 else (
        "/Users/kouverbingham/Downloads/Meditation in Action -- by Chögyam Trungpa -- ( WeLib.org ).pdf"
    )
    out = sys.argv[2] if len(sys.argv) > 2 else "sentences.jsonl"
    main(pdf, out)
