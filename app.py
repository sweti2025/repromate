"""ReproMate - turn a stack trace into a fix plan.

Pipeline: paste an error -> Tavily searches the web for that exact error and the
right docs -> Nebius (OpenAI-compatible chat completions) turns the hits into a
short diagnosis plus ordered fix steps with sources.

Run:  python3 app.py        (http://localhost:8000)
Env:  TAVILY_API_KEY, NEBIUS_API_KEY, NEBIUS_BASE_URL, NEBIUS_MODEL
"""
import json
import os
import re
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

TAVILY_KEY = os.environ.get("TAVILY_API_KEY", "")
NEBIUS_KEY = os.environ.get("NEBIUS_API_KEY", "")
NEBIUS_BASE = os.environ.get("NEBIUS_BASE_URL", "https://api.studio.nebius.ai/v1")
NEBIUS_MODEL = os.environ.get("NEBIUS_MODEL", "meta-llama/Meta-Llama-3.1-70B-Instruct")
HERE = os.path.dirname(os.path.abspath(__file__))


def post_json(url, payload, headers=None, timeout=45):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def clean_query(error_text):
    """First meaningful line of a traceback is the best search query."""
    lines = [l.strip() for l in error_text.strip().splitlines() if l.strip()]
    if not lines:
        return ""
    for line in reversed(lines):
        if re.search(r"(Error|Exception|error:|failed|denied|not found)", line, re.I):
            return line[:300]
    return lines[-1][:300]


def tavily_search(query, env_hint=""):
    if not TAVILY_KEY:
        return []
    payload = {
        "api_key": TAVILY_KEY,
        "query": (query + " " + env_hint).strip(),
        "max_results": 5,
        "search_depth": "basic",
        "include_answer": False,
    }
    out = post_json("https://api.tavily.com/search", payload)
    return [
        {"title": r.get("title", ""), "url": r.get("url", ""), "snippet": (r.get("content") or "")[:400]}
        for r in out.get("results", [])
    ]


def nebius_diagnose(query, sources):
    """Ask Nebius for a diagnosis + ordered steps. Returns None without a key."""
    if not NEBIUS_KEY:
        return None
    context = "\n\n".join(
        f"[{i+1}] {s['title']}\n{s['url']}\n{s['snippet']}" for i, s in enumerate(sources)
    )
    prompt = (
        "You are a debugging assistant. Given a developer's error and web sources, "
        "reply with: a one-line diagnosis, then 3-6 numbered fix steps, each naming the "
        "source number it comes from. Be concrete and terse.\n\n"
        f"ERROR:\n{query}\n\nSOURCES:\n{context}"
    )
    payload = {
        "model": NEBIUS_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "max_tokens": 700,
    }
    out = post_json(
        f"{NEBIUS_BASE.rstrip('/')}/chat/completions",
        payload,
        {"Authorization": f"Bearer {NEBIUS_KEY}"},
    )
    return out["choices"][0]["message"]["content"].strip()


def read_ui():
    for rel in ("static/index.html", "index.html"):
        path = os.path.join(HERE, rel)
        if os.path.exists(path):
            with open(path, "rb") as f:
                return f.read()
    return b"<h1>ReproMate</h1><p>UI file missing.</p>"


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            return self._send(200, read_ui(), "text/html; charset=utf-8")
        return self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if urlparse(self.path).path != "/api/diagnose":
            return self._send(404, json.dumps({"error": "not found"}))
        length = int(self.headers.get("Content-Length", 0))
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, json.dumps({"error": "bad json"}))
        error = (body.get("error") or "").strip()
        env_hint = (body.get("env") or "").strip()
        if not error:
            return self._send(400, json.dumps({"error": "paste an error first"}))
        query = clean_query(error)
        try:
            sources = tavily_search(query, env_hint)
        except Exception as exc:  # network / key problems
            return self._send(502, json.dumps({"error": f"tavily: {exc}", "query": query}))
        try:
            plan = nebius_diagnose(query, sources)
            engine = "nebius" if plan else "sources-only"
        except Exception as exc:
            plan = None
            engine = f"nebius-error: {exc}"
        return self._send(200, json.dumps({
            "query": query,
            "sources": sources,
            "plan": plan,
            "engine": engine,
            "nebius_configured": bool(NEBIUS_KEY),
        }))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"ReproMate on http://localhost:{port}")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
