# Architecture

```text
paper text
  -> chunking (sentence units)
  -> Grok API extraction (or offline heuristic fallback)
  -> strict JSON schema validation
  -> merge chunk summaries
  -> Korean markdown report / evaluation
```

## Modules
- planner: topic -> research questions
- sources: dedupe and rank sources
- citations: check whether a claim is supported by source text
- report_ko: structured summary -> Korean markdown
- evaluate: required-field completeness score

## Safety
- API keys only via environment variables, never committed.
- Offline results are labelled offline / low confidence.
- No invented sources or numbers.
