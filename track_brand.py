#!/usr/bin/env python3
"""Ask AI models your buyers' questions and see whether they mention your brand.

Runs the AI Answer Brand Tracker actor on Apify (https://dasteh.app/go/github-ai-answer-brand-tracker)
and prints each brand's mention rate and share of voice per question. Python 3.9+, standard library only.

    export APIFY_TOKEN=...   # console.apify.com > Settings > API & Integrations
    python3 track_brand.py --query "best web scraping platform" --brand Apify --brand Octoparse
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

ACTOR = "nimsical~ai-answer-brand-tracker"
DEFAULT_MODELS = ["google/gemini-2.5-flash-lite", "openai/gpt-5-mini"]


API = "https://api.apify.com/v2"
DONE = {"SUCCEEDED", "FAILED", "TIMED-OUT", "ABORTED"}


def _call(method, url, token, body=None, opener=urllib.request.urlopen):
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), method=method,
                                 headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with opener(req, timeout=90) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError("Apify API error %s: %s" % (e.code, e.read().decode(errors="replace")[:500]))
    except urllib.error.URLError as e:
        raise RuntimeError("Network error talking to Apify: %s" % e.reason)


def run_actor(actor, run_input, token, opener=urllib.request.urlopen, log=lambda msg: print(msg, file=sys.stderr)):
    """Start a run, wait for it to finish (any length), return its dataset items.

    Uses the async API: POST /acts/{actor}/runs, poll /actor-runs/{id} with waitForFinish, then read the
    run's default dataset. (The one-call run-sync endpoint gives up after 300 s while the run keeps going.)
    """
    run = _call("POST", "%s/acts/%s/runs?waitForFinish=60" % (API, actor), token, run_input, opener)["data"]
    while run["status"] not in DONE:
        log("run %s is %s..." % (run["id"], run["status"]))
        run = _call("GET", "%s/actor-runs/%s?waitForFinish=60" % (API, run["id"]), token, None, opener)["data"]
    if run["status"] != "SUCCEEDED":
        log("run %s ended %s; returning the rows it wrote (they say why)" % (run["id"], run["status"]))
    return _call("GET", "%s/datasets/%s/items?clean=true&format=json" % (API, run["defaultDatasetId"]),
                 token, None, opener)


def summarize(items):
    """One block per question, from the actor's free query_summary rows."""
    lines = []
    for row in items:
        if row.get("type") != "query_summary":
            continue
        lines.append('"%s"  (%s answers, %s errors)' % (row["query"], row.get("answers"), row.get("errors")))
        for b in row.get("brands", []):
            rate = "n/a" if b.get("mention_rate") is None else "%.0f%%" % (100 * b["mention_rate"])
            sov = "n/a" if b.get("share_of_voice") is None else "%.0f%%" % (100 * b["share_of_voice"])
            per_model = ", ".join("%s %s/%s" % (m["model"].split("/")[-1], m.get("mentions"), m.get("answers"))
                                  for m in b.get("by_model", []))
            lines.append("  %-20s mentioned in %-5s share of voice %-5s  [%s]" % (b["brand"], rate, sov, per_model))
    errors = [r for r in items if r.get("type") == "error"]
    if errors:
        lines.append("%d answer(s) failed: %s" % (len(errors), ", ".join(sorted({r.get("reason", "?") for r in errors}))))
    return "\n".join(lines) or "No summary rows returned."


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--query", action="append", required=True, help="a question your buyers ask (repeatable)")
    ap.add_argument("--brand", action="append", required=True, help="a brand to detect (repeatable; add competitors)")
    ap.add_argument("--model", action="append", help="OpenRouter model ID (repeatable; default: %s)" % ", ".join(DEFAULT_MODELS))
    ap.add_argument("--repetitions", type=int, default=1, help="asks per model and question, 1-5 (use 3-5 for stable rates)")
    ap.add_argument("--out", help="also save every row as JSON to this file")
    a = ap.parse_args(argv)
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        raise SystemExit("Set APIFY_TOKEN (console.apify.com > Settings > API & Integrations).")
    try:
        items = run_actor(ACTOR, {"queries": a.query, "brands": a.brand, "models": a.model or DEFAULT_MODELS,
                                  "repetitions": a.repetitions}, token)
    except RuntimeError as e:
        raise SystemExit(str(e))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(items, f, indent=1, ensure_ascii=False)
    print(summarize(items))
    return 0


if __name__ == "__main__":
    sys.exit(main())
