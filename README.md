# grok-research-agent

Turn a paper draft, an abstract, or a pile of research notes into one fixed-shape JSON summary:
problem, method, findings, limitations, future work, key terms.

It calls the [xAI Grok API](https://docs.x.ai) through the OpenAI-compatible SDK, checks the
model's answer against a strict schema, and still returns something usable when there is no
API key or the model answers with broken JSON.

```console
$ gra --input examples/sample_paper.md --offline --quiet
{
  "summary": {
    "title": "Sparse Attention for Long-Context Retrieval",
    "problem": "This paper addresses that cost for document-level retrieval, where most tokens are irrelevant to the query.",
    "method": "We propose a sparsely gated attention block that selects a fixed number of key spans per query before the attention softmax.",
    "findings": [
      "Results show that recall@10 improves by 4.1 points on long-document benchmarks while inference memory falls to 38% of the dense baseline.",
      "We also find that the gate transfers to a smaller reranker with a 1.9 point drop in recall."
    ],
    "limitations": ["A limitation is that we only evaluated on English documents, ..."],
    "future_work": ["In future work we plan to extend the gating to multilingual corpora ..."],
    "key_terms": ["Attention", "document", "gate", "Long", "query", "Retrieval", "..."],
    "confidence": "low",
    "notes": "Heuristic mode: fields were selected by cue phrase, not written by a model. ..."
  },
  "meta": {"mode": "offline", "model": null, "chunks": 1, "truncated": false, "chars": 1147}
}
```

That run is the heuristic path (`"mode": "offline"`, `"confidence": "low"`). With
`XAI_API_KEY` set the same command returns `"mode": "model"`, `"model": "grok-4"`, and fields
written by the model instead of selected by cue phrase.

## Why this exists

Summarising a paper by hand is slow, and asking a chat model for "a summary" gives a different
shape every time — which makes the output impossible to batch, diff, or feed into anything else.
The two things worth fixing are therefore boring and practical:

1. **A stable schema.** Every run produces the same keys, so summaries can be collected into a
   table, compared across papers, or post-processed without a parser per paper.
2. **A believable result when the model is unavailable.** A keyword baseline keeps the tool
   working offline, in CI, and on a laptop without an API key — and makes the tests runnable.

## Layout

```
src/grok_research_agent/
  cli.py          argument parsing, file IO, exit codes
  summarize.py    chunk -> per-chunk extraction -> synthesis, with fallbacks
  chunking.py     sentence-aware chunking with overlap
  prompts.py      system prompt and JSON schema hint
  client.py       Grok client over the OpenAI SDK (imported lazily)
  schema.py       Summary dataclass: tolerant parsing, merging, caps
  jsonutil.py     extract a JSON object from a model reply
  offline.py      dependency-free heuristic extractor
examples/sample_paper.md
examples/sample_summary.json   the offline output for the sample above
tests/            unit tests; no network and no API key
```

## Install

```console
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt        # openai SDK, only needed for API mode
pip install -e .                       # installs the `gra` command
```

Python 3.10 or newer. The offline path uses only the standard library, so `--offline` works
before anything is installed.

## Use

```console
export XAI_API_KEY=...                 # https://console.x.ai
gra --input paper.md --out summary.json

gra --input notes.txt --offline        # heuristic mode, no network
cat paper.md | gra --input - --model grok-4 --max-chunks 6
```

| flag | default | meaning |
| --- | --- | --- |
| `--input` | required | text/markdown file, or `-` for stdin |
| `--out` | stdout | write the JSON here instead of printing it |
| `--offline` | off | never call the API |
| `--model` | `$XAI_MODEL` or `grok-4` | model id |
| `--max-chars` | 3500 | characters per chunk |
| `--max-chunks` | 8 | chunks actually read; longer inputs are truncated and flagged |

Exit codes: `0` success, `1` unreadable input or empty text, `2` bad arguments.

## How it works

**Chunking.** Text is split into sentences (also at paragraph breaks) and packed into chunks of
at most `--max-chars`, carrying the last sentence of the previous chunk as overlap so a result
that straddles a boundary keeps its context. Sentences longer than a chunk are hard-split.

**Extraction.** Each chunk is sent alone with the schema hint, at `temperature=0.2`, and the
reply is parsed tolerantly: code fences, a leading sentence, or trailing prose around the JSON
are ignored. If parsing fails, the call is retried once with an explicit "only JSON" reminder;
if it fails again, that chunk falls back to the heuristic extractor and the `meta`/`notes` fields
say so.

**Synthesis.** With more than one chunk the partial summaries are merged into a final one by a
second call; a failure there is not fatal because the mechanical merge already produced a valid
`Summary`. Merging deduplicates near-identical items, keeps first-seen order, and caps list
length.

**Heuristic mode.** A cue-phrase baseline (`we propose`, `results show`, `limitation`, … plus
Korean cues such as `제안`, `결과`, `한계`) picks the most relevant sentences per field and takes
acronyms and frequent terms as key words. It is deliberately simple and marked
`"confidence": "low"` — it is not a substitute for the model, only a floor.

## Tests

```console
python -m pytest -q            # or: python -m unittest discover -s tests
```

The suite covers chunking limits and overlap, tolerant schema parsing and merging, the JSON
extractor, the heuristic extractor (English and Korean), the fallback path with a stub client
that returns garbage, and a CLI round trip. Nothing in it touches the network.

## What it does not do

- **No PDF or HTML parsing.** Feed it plain text or Markdown; conversion is deliberately left
  out so the agent has one job.
- **No retrieval or citation grounding.** It summarises only the text it is given, and it can
  still misread a subtle claim; `confidence` is the model's own estimate, not a verification.
- **No live-API test.** The API path is exercised with a stub client in the tests, not against a
  paid endpoint. Model ids change over time, so `--model` and `XAI_MODEL` are configurable.
- **Not a literature manager.** No database, no embeddings, no comparison across papers — though
  the fixed schema is what such a layer would be built on.
