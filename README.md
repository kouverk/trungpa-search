# trungpa-search

Find sentences matching a remembered syntactic form in a PDF book.

## Pipeline

```
PDF ──extract.py──▶ sentences.jsonl ──prefilter.py──▶ candidates.jsonl ──judge.py──▶ ranked.jsonl
```

1. **extract.py** — pulls clean prose from the PDF, de-hyphenates line breaks, splits into sentences.
2. **prefilter.py** — cheap regex filter: keeps any sentence with at least one of (concession opener / acceptance phrase / precision-flavored coda).
3. **judge.py** — sends candidates to Claude in batches with prompt caching; gets a 0–3 score and a one-line reason for each.

## Usage

```bash
python3 extract.py "/path/to/book.pdf"
python3 prefilter.py
export ANTHROPIC_API_KEY=sk-ant-...
python3 judge.py
```

## Adapting to a new search

The target form lives in two places:
- `prefilter.py` — three regexes: `OPENER`, `ACCEPTANCE`, `CODA`
- `judge.py` — the `FORM_DESCRIPTION` system prompt (cached)

Edit both to match a new pattern, then rerun.
