# Track whether AI models mention your brand

Ask AI models the questions your buyers ask, such as "best web scraping platform" or "best CRM for a small
agency", and see whether your brand and your competitors appear in the answers. You get each brand's
**mention rate** and **share of voice**, per question and per model.

This repo is a tiny command-line wrapper around the
[AI Answer Brand Tracker](https://dasteh.app/go/github-ai-answer-brand-tracker) actor on Apify. It is one
Python file with no dependencies. Step-by-step guide: https://dasteh.app/guides/track-brand-mentions-in-ai-answers/

## Run it

You need Python 3.9+ and an Apify account. Runs are billed to your account; see the
[Store page](https://dasteh.app/go/github-ai-answer-brand-tracker) for current pricing.

```bash
export APIFY_TOKEN=...   # console.apify.com > Settings > API & Integrations
python3 track_brand.py \
  --query "best web scraping platform" \
  --query "how do I scrape a website without coding?" \
  --brand Apify --brand Octoparse --brand "Bright Data" \
  --repetitions 3 --out rows.json
```

The script calls the actor through Apify's run-sync API, waits for the run to finish, and prints one block
per question. Each block shows every brand's mention rate, its share of voice, and how many answers per
model mentioned it. `--out` saves every row (full answer text, snippets, first-mention positions) as JSON.

Options:
- `--model` takes any OpenRouter chat model ID and can be repeated. The default is `google/gemini-2.5-flash-lite`
  plus `openai/gpt-5-mini`.
- `--repetitions` sets how many times each model gets each question (1-5). Answers vary between asks, so
  3-5 gives stable rates.

## What it measures, honestly

- **These are model answers, not live web search.** The models answer from their training data, with web
  search off. That is not what ChatGPT Search, Perplexity or Google AI Overviews show, and web-search models
  are rejected.
- **API models are not the consumer apps.** `openai/gpt-5-mini` via the API isn't the ChatGPT app, which adds
  its own prompt, memory and sometimes search. Treat the results as a proxy for what the model family
  believes.
- **Matching is by name only.** It is case-insensitive and whole-word, and tolerates plurals and
  possessives. It doesn't judge whether a mention is positive or negative, so read the snippets.

## License

MIT. See `LICENSE`.
