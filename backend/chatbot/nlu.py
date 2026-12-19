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
           "hua", "hui", "chalega", "chalegi", "din", "ho", "gaya", "gayi", "raha", "rahi", "hum", "ghar", "wala", "hata", "hatao", "mehman", "mehmaan"},
    "kn": {"yaavaga", "yavaga", "enu", "eshtu", "beku", "illa", "maadi", "madi", "nanna", "nange", "hege",
           "elli", "ide", "aytu", "aaytu", "agide", "ivattu", "naale", "swalpa", "heli", "kodi", "naavu",
           "barthare", "maadilla", "khaali", "hogthidivi", "barutte", "barthilla", "athithigalu", "tegedu", "tegi"},
    "ta": {"enna", "eppo", "eppodhu", "eppadi", "evvalavu", "vendum", "venum", "illai", "enakku",
           "inniku", "naalai", "sollu", "sollunga", "irukku", "aachu", "panna", "pannunga", "naanga",
           "porom", "oorukku", "varum", "varanga", "enga", "theerum", "samaikkala", "varavillai", "virundhinar", "neekku"},
    "te": {"enti", "eppudu", "ela", "entha", "kavali", "ledu", "naa", "naaku", "cheppu", "cheppandi",
           "undi", "ayindi", "ivala", "repu", "cheyyi", "cheyandi", "ekkada", "atithulu", "ravatledu", "tolaginchu"},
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
WEEKEND_WORDS = ("weekend", "वीकेंड", "ವೀಕೆಂಡ್", "வார இறுதி", "వీకెండ్")
WEEKDAYS = {w: i for i, names in enumerate((
    ("monday", "mon", "somvar", "सोमवार", "ಸೋಮವಾರ", "திங்கள்", "సోమవారం"),
    ("tuesday", "tue", "tues", "mangalvar", "मंगलवार", "ಮಂಗಳವಾರ", "செவ்வாய்", "మంగళవారం"),
    ("wednesday", "wed", "budhvar", "बुधवार", "ಬುಧವಾರ", "புதன்", "బుధవారం"),
    ("thursday", "thu", "thurs", "guruvar", "गुरुवार", "ಗುರುವಾರ", "வியாழன்", "గురువారం"),
    ("friday", "fri", "shukravar", "शुक्रवार", "ಶುಕ್ರವಾರ", "வெள்ளி", "శుక్రవారం"),
    ("saturday", "sat", "shanivar", "शनिवार", "ಶನಿವಾರ", "சனி", "శనివారం"),
    ("sunday", "sun", "ravivar", "itvaar", "रविवार", "ಭಾನುವಾರ", "ஞாயிறு", "ఆదివారం"))) for w in names}
MONTHS = {w: i + 1 for i, names in enumerate((
    ("jan", "january", "जनवरी"), ("feb", "february", "फरवरी"), ("mar", "march", "मार्च"), ("apr", "april", "अप्रैल"),
    ("may", "मई"), ("jun", "june", "जून"), ("jul", "july", "जुलाई"), ("aug", "august", "अगस्त"),
    ("sep", "sept", "september", "सितंबर"), ("oct", "october", "अक्टूबर"), ("nov", "november", "नवंबर"),
    ("dec", "december", "दिसंबर"))) for w in names}
_MON = "|".join(sorted(MONTHS, key=len, reverse=True))
_SEP = r"\s*(?:-|–|to|till|until|and|se)\s*"
_ORD = r"(?:st|nd|rd|th)?"
ABS_DATES = (   # (pattern, kind), most specific first
    (re.compile(rf"(?<![\w.])(\d{{1,2}}){_ORD}\s*(?:of\s+)?({_MON})?{_SEP}(\d{{1,2}}){_ORD}\s*(?:of\s+)?({_MON})(?!\w)"), "range_dm"),
    (re.compile(rf"(?<!\w)({_MON})\s*(\d{{1,2}}){_ORD}{_SEP}({_MON})?\s*(\d{{1,2}}){_ORD}(?!\w)"), "range_md"),
    (re.compile(rf"(?<![\w.])(\d{{1,2}}){_ORD}\s*(?:of\s+)?({_MON})(?!\w)"), "dm"),
    (re.compile(rf"(?<!\w)({_MON})\s*(\d{{1,2}}){_ORD}(?!\w)"), "md"),
    (re.compile(r"(?<![\w./-])(\d{1,2})[/-](\d{1,2})(?:[/-](\d{4}|\d{2}))?(?![\w.])"), "num"),
    (re.compile(r"(?<!\w)(\d{1,2})(?:st|nd|rd|th)(?!\w)"), "day"),
)
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
                "couple": 2, "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "eradu": 2, "mooru": 3,
                "naalku": 4, "rendu": 2, "moonu": 3, "naalu": 4, "moodu": 3, "nalugu": 4}
PEOPLE_RE = re.compile(r"(?<![\w.])(\d{1,2}|" + "|".join(NUMBER_WORDS) + r")\s+(?:of\s+|more\s+|extra\s+|new\s+|my\s+)?"
                       r"(?:guests?|people|persons?|relatives?|visitors?|friends?|cousins?|members?|adults?|kids|log\b|jana\b|"
                       r"per\b|mandi\b|mehm\w*|athithi\w*|मेहमान|लोग|ಜನ|ಅತಿಥಿ|பேர்|விருந்தின|మంది|అతిథ)")


def _mk(y, m, d):
    try:
        return date(y, m, d)
    except ValueError:
        return None


def _future(today, m, d):
    """The next such date (a date up to 10 days ago still means this year)."""
    x = _mk(today.year, m, d)
    if x and (today - x).days > 10:
        x = _mk(today.year + 1, m, d)
    return x


def absolute_dates(low, today):
    """Returns (start, end, text without the date), or (None, None, low)."""
    for rx, kind in ABS_DATES:
        m = rx.search(low)
        if not m:
            continue
        g = m.groups()
        start = end = None
        if kind == "range_dm":
            start, end = _future(today, MONTHS[g[1] or g[3]], int(g[0])), _future(today, MONTHS[g[3]], int(g[2]))
        elif kind == "range_md":
            start, end = _future(today, MONTHS[g[0]], int(g[1])), _future(today, MONTHS[g[2] or g[0]], int(g[3]))
        elif kind == "dm":
            start = end = _future(today, MONTHS[g[1]], int(g[0]))
        elif kind == "md":
            start = end = _future(today, MONTHS[g[0]], int(g[1]))
        elif kind == "num" and g[2]:
            start = end = _mk(int(g[2]) + (2000 if len(g[2]) == 2 else 0), int(g[1]), int(g[0]))
        elif kind == "num":
            start = end = _future(today, int(g[1]), int(g[0]))
        elif kind == "day":
            start = _mk(today.year, today.month, int(g[0]))
            if not start or start < today:
                y, mth = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
                start = _mk(y, mth, int(g[0]))
            end = start
        if start and end and end < start:
            end = _mk(end.year + 1, end.month, end.day)
        if start and end and (end - start).days <= 90:
            return start, end, low[:m.start()] + " " + low[m.end():]
    return None, None, low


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

    # Dates: "25 december", "22-24 dec", "sunday", "next week", "this weekend", "tomorrow", "for 3 days"
    start, end, rest = absolute_dates(low, today)
    weekday = next((i for w, i in WEEKDAYS.items() if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", low)), None)
    if start:
        pass
    elif re.search(r"day after tomorrow|\bparso\b|परसों|ನಾಡಿದ್ದು|நாளை மறுநாள்|ఎల్లుండి", low):
        start = end = today + timedelta(days=2)
    elif weekday is not None:
        start = end = today + timedelta(days=(weekday - today.weekday()) % 7)
    elif any(w in low for w in WEEKEND_WORDS):
        start = today if today.weekday() == 6 else today + timedelta(days=5 - today.weekday())
        end = start if today.weekday() == 6 else start + timedelta(days=1)
        if "next weekend" in low:
            start = today + timedelta(days=12 - today.weekday())
            end = start + timedelta(days=1)
    elif re.search(r"next week|agle hafte|अगले हफ्ते|ಮುಂದಿನ ವಾರ|அடுத்த வாரம்|వచ్చే వారం", low):
        start = today + timedelta(days=7 - today.weekday())
        end = start + timedelta(days=6)
    elif re.search(r"this week\b|is hafte", low):
        start, end = today, today + timedelta(days=6 - today.weekday())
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
        rest = rest.replace(m.group(0), " ")
    elif re.search(r"\b(for )?(a|one|1) week\b|ek hafte|एक हफ्ते", low):
        start = start or today
        end = start + timedelta(days=6)
        rest = re.sub(r"\b(one|1) week\b", " ", rest)

    # How many people: never a number that belongs to a date or a duration
    m = PEOPLE_RE.search(rest)
    if m:
        ents["people"] = NUMBER_WORDS.get(m.group(1)) or int(m.group(1))
    else:
        left = [float(n) for n in NUMBER_RE.findall(rest)]
        if len(left) == 1 and left[0] == int(left[0]) and 1 <= left[0] <= 50:
            ents["people"] = int(left[0])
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
        with open(os.path.join(DATA_DIR, "app_help.json"), encoding="utf-8") as f:
            self.help = {e["id"]: e for e in json.load(f)["entries"] + self.kb}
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
