# ReproMate

Paste a stack trace, get a fix plan with sources.

ReproMate reads the error, searches the web for that exact failure with **Tavily**,
then asks **Nebius** to turn the hits into a one-line diagnosis and an ordered fix
plan where every step names the source it came from.

Built for the **Works on My Machine** track of Hack The New Year 2027.

- **Demo recording** (one continuous screen capture of a real run, no cuts):
  https://drive.google.com/file/d/1ZYS-DOup-NT17BWsIPjvniO8OFPi2DGz/view
- **Project documentation:** [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md)
- **Live demo on request:** `python3 app.py` starts it in one command, no install step.

## Why this exists

The first ten minutes of a bug are spent searching. You copy the last line of a
traceback, paste it into a search box, open four tabs, and work out which answer
actually applies to your version, your OS and your install. ReproMate does that
step for you: it isolates the line that names the real failure, searches for it,
and hands back a short plan with the links attached, so you can check the reasoning
instead of trusting it.

## Run it

```bash
export TAVILY_API_KEY=tvly-...        # required for search
export NEBIUS_API_KEY=...             # optional; enables the reasoning step
export NEBIUS_BASE_URL=https://api.studio.nebius.ai/v1
export NEBIUS_MODEL=meta-llama/Meta-Llama-3.1-70B-Instruct
python3 app.py                        # http://localhost:8000
```

Standard library only, no pip install, no build step. `app.py` serves the page and
the API from one process.

## How it works

1. `clean_query()` pulls the most specific line out of a traceback (the last line
   that names an error), so the search is about the real failure, not the file path.
2. Tavily `/search` returns the top five results for that error plus the environment
   hint, which is what keeps an answer relevant to your version and OS.
3. Nebius `/chat/completions` receives the error and the numbered sources and returns
   a diagnosis plus numbered fix steps, each naming the source number it came from.
4. Without a Nebius key the app still answers: it shows the sources, labelled
   `sources-only`, so the tool degrades instead of breaking.

## Integrations

| Partner | Endpoint | State in this repo |
| --- | --- | --- |
| Tavily | `POST https://api.tavily.com/search` | Live. Every run in the demo is a real search. |
| Nebius | `POST https://api.studio.nebius.ai/v1/chat/completions` | Implemented and wired to `NEBIUS_API_KEY`. A Nebius key needs billing on the account (card or promo code), which we did not have at submission time, so the reasoning step is off in the recording and turns on with the key. |

## API

`POST /api/diagnose` with `{"error": "...", "env": "python 3.10, venv"}` returns

```json
{
  "query": "django.db.utils.OperationalError: could not connect to server:",
  "sources": [{"title": "...", "url": "...", "snippet": "..."}],
  "plan": "one-line diagnosis, then numbered steps citing sources",
  "engine": "nebius | sources-only",
  "nebius_configured": false
}
```

## Repo layout

```
app.py                  server, query cleaning, Tavily call, Nebius call
static/index.html       the page
docs/DOCUMENTATION.md   how it is built, what is live, what is limited
demo/repromate-demo.mp4 one continuous recording of a real run
deck/                   jury deck (html + pdf)
```
