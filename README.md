# Regex Lab

A small NLP app where every "smart" feature is actually a regular expression.
Backend is Flask + Python's `re` module; frontend is plain HTML/CSS/JS with a
navy blue theme.

## What it does

- **Tokenizing & sentence splitting** — `re` patterns split raw text into
  words and sentences.
- **Entity extraction** — regexes pull out emails, URLs, hashtags, mentions,
  dates, times, money amounts, and phone numbers, then highlight them inline
  in the text with hover labels.
- **Proper noun detection** — a simple heuristic regex flags capitalized,
  non-sentence-initial words.
- **Word frequency** — token counts after stripping a small stopword list.
- **Sentiment scoring** — counts positive/negative keyword matches and maps
  the ratio to a gauge.
- **Rule-based chatbot** — an ordered list of `(pattern, reply)` rules; the
  first regex that matches your message wins.

## Run it

```bash
cd nlp-regex-lab
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

## Project structure

```
nlp-regex-lab/
├── app.py                 # Flask app + all the re-based NLP logic
├── requirements.txt
├── templates/
│   └── index.html         # page layout
└── static/
    ├── css/style.css      # navy theme
    └── js/script.js       # calls the API, renders highlights/charts/chat
```

## Extending it

- Add more entity patterns to `ENTITY_PATTERNS` in `app.py`.
- Add more chatbot rules to `CHAT_RULES` — order matters, first match wins.
- Swap `POSITIVE_WORDS` / `NEGATIVE_WORDS` for a bigger lexicon if you want
  finer-grained sentiment.
