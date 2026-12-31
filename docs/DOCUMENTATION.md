# ReproMate - project documentation

ReproMate turns a stack trace into a fix plan you can check. One page, one command,
no dependencies.

- Track: Works on My Machine, Hack The New Year 2027
- Entry: solo, Sweti Yadav
- Demo recording (one continuous capture of a real run): https://drive.google.com/file/d/1ZYS-DOup-NT17BWsIPjvniO8OFPi2DGz/view

## 1. The problem

A developer hits an error, copies the last line of the traceback, and searches for it.
The search usually works, but the work around it does not: the same error text means
different fixes on different versions, and the first results are often for another
language, another framework or another operating system. The useful part of the job is
picking the line that names the real failure and matching an answer to your setup.

ReproMate does that selection step, then returns a short plan where each step points at
the source it came from, so the developer can verify the advice rather than trust it.

## 2. What it does

Input: an error or stack trace, plus an optional environment hint (`python 3.12, Django 5.0, macOS 14`).

Output:

- the query it actually searched, so you can see what it thought the failure was
- five sources with title, link and a snippet
- with a Nebius key: a one-line diagnosis and three to six ordered fix steps, each
  naming the source number it used
- the engine that produced the answer: `nebius`, `sources-only`, or a labelled error

## 3. Architecture

```
browser (static/index.html)
   |  POST /api/diagnose  {error, env}
   v
app.py  (Python 3, standard library only, one process, one port)
   |
   +-- clean_query()        pick the line that names the failure
   |
   +-- tavily_search()  ->  POST https://api.tavily.com/search
   |                        top 5 results for "<error line> <env hint>"
   |
   +-- nebius_diagnose() -> POST https://api.studio.nebius.ai/v1/chat/completions
   |                        model: meta-llama/Meta-Llama-3.1-70B-Instruct
   |                        prompt: error + numbered sources -> diagnosis + steps
   |
   +-- JSON response {query, sources, plan, engine, nebius_configured}
```

Choices worth explaining:

- **One process, standard library.** `http.server` and `urllib.request` mean the whole
  project runs with `python3 app.py` on any machine with Python 3. For a debugging tool
  that people should be able to try in ten seconds, an install step is the main reason
  they would not.
- **The query is the product.** `clean_query()` scans the traceback from the bottom up
  and keeps the last line that looks like an error (`Error`, `Exception`, `failed`,
  `denied`, `not found`), capped at 300 characters. The file path and the frame lines
  are what make a search return the wrong answer, so they are dropped.
- **The environment hint goes into the query, not into a filter.** Search engines handle
  "python 3.12 macOS" better than an API filter does, and it costs nothing when the
  field is empty.
- **Degrade, do not break.** If the Nebius call fails or no key is set, the response
  still carries real sources and an engine label that says what happened. A demo that
  breaks when one dependency is missing is worse than a demo that shows less.
- **The reasoning step is told to cite.** The prompt asks for steps that name the source
  number they came from, so the output can be checked line by line against the links.

## 4. Partner integrations

**Tavily - live.** Every run, including the recorded demo, is a real `/search` call with
`max_results: 5`, `search_depth: basic`. The five links in the recording are what the API
returned at that moment, not fixtures.

**Nebius - implemented, key-gated.** `nebius_diagnose()` calls the OpenAI-compatible
`/chat/completions` endpoint on `api.studio.nebius.ai` with `Authorization: Bearer
$NEBIUS_API_KEY`, temperature 0.2 and `max_tokens` 700, and parses
`choices[0].message.content`. The code path is complete and is exercised by the same
request handler the demo uses; the key was not available at submission time because a
Nebius account needs billing set up (a card or a promo code) before it will issue one.
Setting `NEBIUS_API_KEY` and restarting is the only step needed to switch the reasoning
step on; no code change.

## 5. Evidence

- `demo/repromate-demo.mp4` - one continuous screen recording of a real run: page load,
  typing a real Django connection error, the search, and the returned sources. Recorded
  from a live browser session against the running app, no cuts and no stitched frames.
- `demo/shot-result.png` - a still of an earlier run against the pandas error.
- The recorded run's output: query `django.db.utils.OperationalError: could not connect
  to server:`, five sources, engine `sources-only`.

## 6. Limits

- The reasoning step needs a Nebius key, so in this deployment the plan text is replaced
  by a one-line explanation and the sources are shown on their own.
- Search quality follows Tavily: a vague error line ("Something went wrong") gets vague
  results. The tool is honest about this because it shows the query it used.
- No caching and no history. Every request searches again.
- No authentication: it is built to run locally, not to be exposed on a public host.

## 7. What is next

- Turn the reasoning step on with a Nebius key and keep the diagnosis in a structured
  form (JSON steps with `source_id`), so the UI can link each step to its source.
- Cache identical queries for a session to save search credits.
- Let the user paste a whole log file and cluster it into distinct errors, then plan each.
- Save a run as a shareable permalink, which is the version a team would actually use.
