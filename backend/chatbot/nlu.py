"""
SmartLPG offline NLU (no external AI API).

1. Language detection   - Unicode script (Devanagari / Kannada / Tamil / Telugu)
                          + romanised keyword hints ("kab", "yaavaga", "eppo", "eppudu").
2. Intent classifier    - character n-gram TF-IDF + Logistic Regression (scikit-learn).
                          Character n-grams cope with typos, mixed scripts and
                          Hinglish/Kanglish without any tokenizer per language.
3. Knowledge retrieval  - TF-IDF cosine similarity over every question variant
                          in the LPG knowledge base; the best entry is answered
                          in the user's language.
4. Entity extraction    - numbers (incl. native-script digits), cylinder test codes
                          (A-27), relative dates (today, tomorrow, this weekend, kal...).

Everything trains in well under a second when the server starts.
"""
import json
import os
import re
import unicodedata
from datetime import date, timedelta

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
LANGS = ("en", "hi", "kn", "ta", "te")

SCRIPT_RANGES = {
    "hi": (0x0900, 0x097F),   # Devanagari
    "kn": (0x0C80, 0x0CFF),   # Kannada
    "ta": (0x0B80, 0x0BFF),   # Tamil
    "te": (0x0C00, 0x0C7F),   # Telugu
}

# Romanised words that strongly suggest a language (typed with English letters)
ROMAN_HINTS = {
    "hi": {"kab", "kya", "kitna", "kitni", "kitne", "kaise", "mera", "meri", "mujhe", "hai", "hain", "nahi", "nahin",
           "chahiye", "karo", "kijiye", "bata", "batao", "kahan", "aaj", "kal", "khatam", "bacha", "bachi", "aur",
           "hua", "hui", "chalega", "chalegi", "din", "ho", "gaya", "gayi", "raha", "rahi", "hum", "ghar", "wala"},
    "kn": {"yaavaga", "yavaga", "enu", "eshtu", "beku", "illa", "maadi", "madi", "nanna", "nange", "hege",
           "elli", "ide", "aytu", "aaytu", "agide", "ivattu", "naale", "swalpa", "heli", "kodi", "naavu",
           "barthare", "maadilla", "khaali", "hogthidivi", "barutte"},
    "ta": {"enna", "eppo", "eppodhu", "eppadi", "evvalavu", "vendum", "venum", "illai", "enakku",
           "inniku", "naalai", "sollu", "sollunga", "irukku", "aachu", "panna", "pannunga", "naanga",
           "porom", "oorukku", "varum", "varanga", "enga", "theerum", "samaikkala"},
    "te": {"enti", "eppudu", "ela", "entha", "kavali", "ledu", "naa", "naaku", "cheppu", "cheppandi",
           "undi", "ayindi", "ivala", "repu", "cheyyi", "cheyandi", "ekkada"},
}

NATIVE_DIGITS = {}
for base in (0x0966, 0x0CE6, 0x0BE6, 0x0C66):   # Devanagari, Kannada, Tamil, Telugu zero
    for i in range(10):
        NATIVE_DIGITS[chr(base + i)] = str(i)


def to_ascii_digits(text):
    return "".join(NATIVE_DIGITS.get(ch, ch) for ch in text)


def normalize(text):
    text = unicodedata.normalize("NFC", str(text or ""))
    text = to_ascii_digits(text).lower()
    text = re.sub(r"[^\w\s\-ऀ-ൿ]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def detect_language(text):
    """Returns (lang, script_based)."""
    counts = {k: 0 for k in SCRIPT_RANGES}
    for ch in str(text or ""):
        cp = ord(ch)
        for lang, (lo, hi) in SCRIPT_RANGES.items():
            if lo <= cp <= hi:
                counts[lang] += 1
    best = max(counts, key=counts.get)
    if counts[best] > 0:
        return best, True
    words = set(normalize(text).split())
    scores = {lang: len(words & hints) for lang, hints in ROMAN_HINTS.items()}
    best = max(scores, key=scores.get)
    if scores[best] > 0:
        return best, False
    return "en", False


# ------------------------------------------------------------------ entities
TEST_CODE_RE = re.compile(r"\b([abcd])\s*[-/ ]?\s*(\d{2})\b", re.IGNORECASE)
NUMBER_RE = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)(?![\w.])")
DIGITS4_RE = re.compile(r"\b(\d{4})\b")
CONSUMER_RE = re.compile(r"\b([a-z]{2,5}-\d{5,9})\b", re.IGNORECASE)

DATE_WORDS = {
    "today": 0, "tonight": 0, "aaj": 0, "आज": 0, "ivattu": 0, "ಇವತ್ತು": 0, "ಇಂದು": 0,
    "inniku": 0, "இன்று": 0, "இன்னைக்கு": 0, "ivala": 0, "ఈరోజు": 0, "ఈ రోజు": 0,
    "tomorrow": 1, "kal": 1, "कल": 1, "naale": 1, "ನಾಳೆ": 1, "naalai": 1, "நாளை": 1, "repu": 1, "రేపు": 1,
    "yesterday": -1,
}
WEEKEND_WORDS = ("weekend", "वीकेंड", "ವೀಕೆಂಡ್", "வார இறுதி", "వీకెండ్", "saturday", "sunday")


def extract_entities(text, today=None):
    today = today or date.today()
    raw = to_ascii_digits(str(text or ""))
    low = raw.lower()
    ents = {}

    m = TEST_CODE_RE.search(raw)
    if m:
        ents["test_code"] = f"{m.group(1).upper()}-{m.group(2)}"
    nums = [float(n) for n in NUMBER_RE.findall(raw)]
    if nums:
        ents["numbers"] = nums
    m = DIGITS4_RE.search(raw)
    if m:
        ents["digits4"] = m.group(1)
    m = CONSUMER_RE.search(raw)
    if m:
        ents["consumer_number"] = m.group(1).upper()

    # Dates: "this weekend", "today", "tomorrow", "for 3 days"
    start = end = None
    if any(w in low for w in WEEKEND_WORDS):
        sat = today + timedelta(days=(5 - today.weekday()) % 7)
        start, end = sat, sat + timedelta(days=1)
    else:
        for w, off in DATE_WORDS.items():
            if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", low):
                start = end = today + timedelta(days=off)
                break
    m = re.search(r"(\d+)\s*(days?|din|दिन|ದಿನ|நாள்|நாட்கள்|రోజులు|రోజు)", low)
    if m:
        n = max(1, min(60, int(m.group(1))))
        start = start or today
        end = start + timedelta(days=n - 1)
    if start:
        ents["start_date"], ents["end_date"] = start.isoformat(), (end or start).isoformat()
    return ents


# ------------------------------------------------------------------- models
class NLU:
    def __init__(self):
        with open(os.path.join(DATA_DIR, "intents.json"), encoding="utf-8") as f:
            self.intents = json.load(f)
        with open(os.path.join(DATA_DIR, "knowledge_base.json"), encoding="utf-8") as f:
            self.kb = json.load(f)["entries"]
        self._train()

    def _data_hash(self):
        import hashlib
        h = hashlib.sha256()
        for name in ("intents.json", "knowledge_base.json"):
            with open(os.path.join(DATA_DIR, name), "rb") as f:
                h.update(f.read())
        return h.hexdigest()[:16]

    def _train(self):
        import joblib
        cache = os.path.join(DATA_DIR, "nlu_model.joblib")
        key = self._data_hash()
        try:
            if os.path.exists(cache):
                b = joblib.load(cache)
                if b.get("key") == key:
                    self.__dict__.update(b["state"])
                    return
        except Exception:
            pass
        self._fit()
        try:
            joblib.dump({"key": key, "state": {k: getattr(self, k) for k in (
                "intent_vec", "intent_clf", "n_training_examples", "kb_texts", "kb_index", "kb_vec", "kb_matrix")}}, cache)
        except Exception as e:
            print(f"NLU cache not written (read-only filesystem?): {e}")

    def _fit(self):
        texts, labels = [], []
        for name, spec in self.intents.items():
            for lang_examples in spec["examples"].values():
                for ex in lang_examples:
                    texts.append(normalize(ex))
                    labels.append(name)
        # KB questions form one extra class "faq" so the classifier learns
        # the difference between an account question and a general one.
        for e in self.kb:
            for qs in e["questions"].values():
                for q in qs:
                    texts.append(normalize(q))
                    labels.append("faq")
        self.intent_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True, min_df=1)
        X = self.intent_vec.fit_transform(texts)
        self.intent_clf = LogisticRegression(max_iter=3000, C=12.0, class_weight="balanced")
        self.intent_clf.fit(X, labels)
        self.n_training_examples = len(texts)

        self.kb_texts, self.kb_index = [], []
        for i, e in enumerate(self.kb):
            for qs in e["questions"].values():
                for q in qs:
                    self.kb_texts.append(normalize(q))
                    self.kb_index.append(i)
            for kw in e.get("keywords", []):
                self.kb_texts.append(normalize(kw))
                self.kb_index.append(i)
        self.kb_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True)
        self.kb_matrix = self.kb_vec.fit_transform(self.kb_texts)

    def classify(self, text):
        x = self.intent_vec.transform([normalize(text)])
        probs = self.intent_clf.predict_proba(x)[0]
        order = probs.argsort()[::-1]
        classes = self.intent_clf.classes_
        return [(classes[i], float(probs[i])) for i in order[:3]]

    def search_kb(self, text, top_k=3):
        sims = cosine_similarity(self.kb_vec.transform([normalize(text)]), self.kb_matrix)[0]
        best = {}
        for idx in sims.argsort()[::-1]:
            entry = self.kb_index[idx]
            if entry not in best:
                best[entry] = float(sims[idx])
            if len(best) >= top_k:
                break
        return [(self.kb[i], s) for i, s in best.items()]

    def parse(self, text):
        lang, by_script = detect_language(text)
        return {
            "lang": lang,
            "lang_by_script": by_script,
            "intents": self.classify(text),
            "kb": self.search_kb(text),
            "entities": extract_entities(text),
        }


_nlu = None


def get_nlu():
    global _nlu
    if _nlu is None:
        _nlu = NLU()
    return _nlu
