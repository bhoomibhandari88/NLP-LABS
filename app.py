"""
Regex Lab — a small NLP toy built almost entirely on Python's `re` module.

Every "NLP" feature here (tokenizing, sentence splitting, entity extraction,
sentiment scoring, and the chatbot's intent matching) is implemented with
regular expressions rather than an external NLP library, so you can see the
patterns doing the work.
"""

import re
from collections import Counter

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

# ---------------------------------------------------------------------------
# 1. Core regex patterns
# ---------------------------------------------------------------------------

TOKEN_RE = re.compile(r"\b[A-Za-z][A-Za-z'-]*\b|\d+")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")
WHITESPACE_RE = re.compile(r"\s+")

# Named entity-ish patterns. Order matters: more specific patterns first so
# e.g. a URL doesn't also get partially reported as a mention.
ENTITY_PATTERNS = {
    "EMAIL": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "URL": re.compile(r"https?://[^\s]+|www\.[^\s]+"),
    "HASHTAG": re.compile(r"#\w+"),
    "MENTION": re.compile(r"@\w+"),
    "MONEY": re.compile(r"\$\d+(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?\s?(?:USD|dollars)"),
    "TIME": re.compile(r"\b\d{1,2}:\d{2}\s?(?:[AaPp][Mm])?\b"),
    "DATE": re.compile(
        r"\b\d{1,2}/\d{1,2}/\d{2,4}\b"
        r"|\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
        r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|"
        r"Dec(?:ember)?)\.?\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{2,4}\b"
    ),
    "PHONE": re.compile(r"(?:\+?\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b"),
}

# Simple proper-noun heuristic: a capitalized word that is NOT the first word
# of its sentence is treated as a likely proper noun.
PROPER_NOUN_RE = re.compile(r"\b[A-Z][a-z]+\b")

STOPWORDS = set(
    "a an the and or but if then else so to of in on at for with by from as "
    "is are was were be been being this that these those it its i you he "
    "she they we my your his her their our not no do does did have has had "
    "will would can could should may might just about into over under".split()
)

POSITIVE_WORDS = set(
    "good great happy love excellent amazing awesome fantastic wonderful "
    "nice best perfect glad thanks thank helpful brilliant delighted "
    "pleased excited enjoy enjoyed superb outstanding".split()
)
NEGATIVE_WORDS = set(
    "bad terrible sad hate awful worst horrible disappointed disappointing "
    "angry annoyed annoying frustrated frustrating broken issue problem "
    "poor useless fail failed failing wrong error hurt upset".split()
)

# ---------------------------------------------------------------------------
# 2. Rule-based chatbot — every "intent" is just a regex pattern
# ---------------------------------------------------------------------------

CHAT_RULES = [
    (re.compile(r"\b(hi|hello|hey|yo|greetings)\b", re.I),
     "Hey there! I'm parsing you with regular expressions as we speak."),
    (re.compile(r"\bhow are you\b", re.I),
     "Running clean — no unmatched parentheses in my patterns today."),
    (re.compile(r"\b(bye|goodbye|see you|later)\b", re.I),
     "Catch you later! `\\Z` reached — end of input."),
    (re.compile(r"\b(thanks|thank you|thx)\b", re.I),
     "You're welcome — glad my patterns matched what you needed."),
    (re.compile(r"\bwhat('?s| is) your name\b", re.I),
     "I go by Regex Lab. My whole personality is `import re`."),
    (re.compile(r"\bwhat can you do\b", re.I),
     "I can tokenize text, pull out emails/urls/dates/phone numbers, "
     "score sentiment, and chat a little — all with regex patterns."),
    (re.compile(r"\?\s*$"),
     "Good question. I'm regex-based, so I'm better at pattern matching than "
     "true understanding — but I'll always try to spot something useful."),
    (re.compile(r"\b(regex|regular expression)\b", re.I),
     "Regex is the whole engine here — every feature on this page is a "
     "pattern match under the hood."),
]

FALLBACK_REPLIES = [
    "I didn't match a known pattern there, but I logged the tokens.",
    "No rule fired for that one — try asking what I can do.",
    "That didn't hit any of my patterns. I'm intentionally simple!",
]


def chatbot_reply(message: str) -> str:
    for pattern, reply in CHAT_RULES:
        if pattern.search(message):
            return reply
    # deterministic "fallback" pick based on message length, no randomness
    return FALLBACK_REPLIES[len(message) % len(FALLBACK_REPLIES)]


# ---------------------------------------------------------------------------
# 3. Analysis pipeline
# ---------------------------------------------------------------------------

def clean_text(text: str) -> str:
    return WHITESPACE_RE.sub(" ", text).strip()


def tokenize(text: str):
    return TOKEN_RE.findall(text)


def split_sentences(text: str):
    text = text.strip()
    if not text:
        return []
    parts = SENTENCE_SPLIT_RE.split(text)
    return [p.strip() for p in parts if p.strip()]


def extract_entities(text: str):
    found = []
    for label, pattern in ENTITY_PATTERNS.items():
        for match in pattern.finditer(text):
            found.append({
                "label": label,
                "text": match.group(),
                "start": match.start(),
                "end": match.end(),
            })
    found.sort(key=lambda m: m["start"])
    # drop overlaps (keep first / more specific one found earlier in dict order)
    result, last_end = [], -1
    for m in found:
        if m["start"] >= last_end:
            result.append(m)
            last_end = m["end"]
    return result


def extract_proper_nouns(text: str):
    sentences = split_sentences(text) or [text]
    nouns = []
    for sent in sentences:
        words = sent.split()
        for i, w in enumerate(words):
            cleaned = re.sub(r"[^A-Za-z]", "", w)
            if not cleaned:
                continue
            if i == 0:
                continue  # skip sentence-initial word (capital by default)
            if PROPER_NOUN_RE.fullmatch(cleaned):
                nouns.append(cleaned)
    # unique, order-preserving
    seen = set()
    uniq = []
    for n in nouns:
        if n not in seen:
            seen.add(n)
            uniq.append(n)
    return uniq


def word_frequency(tokens, top_n=10):
    filtered = [t.lower() for t in tokens if t.lower() not in STOPWORDS and len(t) > 1]
    counts = Counter(filtered)
    return counts.most_common(top_n)


def sentiment_score(tokens):
    words = [t.lower() for t in tokens]
    pos = sum(1 for w in words if w in POSITIVE_WORDS)
    neg = sum(1 for w in words if w in NEGATIVE_WORDS)
    total = pos + neg
    if total == 0:
        label, score = "neutral", 0.0
    else:
        score = (pos - neg) / total
        if score > 0.15:
            label = "positive"
        elif score < -0.15:
            label = "negative"
        else:
            label = "neutral"
    return {"label": label, "score": round(score, 2), "positive_hits": pos, "negative_hits": neg}


def text_stats(text: str, tokens, sentences):
    word_lengths = [len(t) for t in tokens if re.fullmatch(r"[A-Za-z'-]+", t)]
    avg_word_len = round(sum(word_lengths) / len(word_lengths), 2) if word_lengths else 0
    avg_sentence_len = round(len(tokens) / len(sentences), 2) if sentences else 0
    return {
        "characters": len(text),
        "words": len(tokens),
        "sentences": len(sentences),
        "avg_word_length": avg_word_len,
        "avg_words_per_sentence": avg_sentence_len,
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/analyze", methods=["POST"])
def analyze():
    data = request.get_json(silent=True) or {}
    raw_text = data.get("text", "")
    text = clean_text(raw_text)

    if not text:
        return jsonify({"error": "No text provided."}), 400

    tokens = tokenize(text)
    sentences = split_sentences(text)

    payload = {
        "cleaned_text": text,
        "tokens": tokens,
        "sentences": sentences,
        "entities": extract_entities(raw_text),
        "proper_nouns": extract_proper_nouns(text),
        "word_frequency": word_frequency(tokens),
        "sentiment": sentiment_score(tokens),
        "stats": text_stats(text, tokens, sentences),
    }
    return jsonify(payload)


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = data.get("message", "")
    if not message.strip():
        return jsonify({"error": "No message provided."}), 400
    return jsonify({"reply": chatbot_reply(message)})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
