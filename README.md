# ReproMate

Paste the error you are stuck on. ReproMate searches the web for that exact error
with **Tavily**, then asks **Nebius** (OpenAI-compatible chat completions) to turn
the hits into a one-line diagnosis and an ordered fix plan with sources.

Built for the Works on My Machine track of Hack The New Year 2027.

**A live demo is available on request** - run `python3 app.py`, no build step, no dependencies.

## Run it

```bash
export TAVILY_API_KEY=tvly-...        # required for search
export NEBIUS_API_KEY=...             # optional; enables the reasoning step
export NEBIUS_BASE_URL=https://api.studio.nebius.ai/v1
export NEBIUS_MODEL=meta-llama/Meta-Llama-3.1-70B-Instruct
python3 app.py                        # http://localhost:8000
```

Standard library only, no pip install. `app.py` serves `index.html` and the API.

## How it works

1. `clean_query()` pulls the most specific line out of a traceback (the last line
   that looks like an error), so the search is about the real failure, not the path.
2. Tavily `/search` returns the top five results for that error plus the environment hint.
3. Nebius `/chat/completions` receives the error and the numbered sources and returns
   a diagnosis and numbered steps, each citing a source.
4. Without a Nebius key the app still works and shows the sources, labelled
   `sources-only`, so the tool degrades instead of breaking.

## API

`POST /api/diagnose` with `{"error": "...", "env": "python 3.10, venv"}` returns
`{query, sources[], plan, engine}`.

## Status

Tavily integration is live and tested end to end. The Nebius call is implemented
against the OpenAI-compatible endpoint with the key read from `NEBIUS_API_KEY`; a
Nebius key was not available for this round (their free tier asks for a card or a
promo code), so the app currently runs in `sources-only` mode and the reasoning
step activates as soon as a key is present, with no code change.
