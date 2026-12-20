"""Text preprocessing pipeline using NLTK with reliable offline fallback."""

import re
from typing import List, Set

# Curated fallback English stop words (used if NLTK stopwords corpus is unavailable)
FALLBACK_STOP_WORDS: Set[str] = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
    "any", "are", "aren't", "as", "at", "be", "because", "been", "before", "being",
    "below", "between", "both", "but", "by", "can", "cannot", "could", "couldn't",
    "did", "didn't", "do", "does", "doesn't", "doing", "don't", "down", "during",
    "each", "few", "for", "from", "further", "had", "hadn't", "has", "hasn't",
    "have", "haven't", "having", "he", "her", "here", "hers", "herself", "him",
    "himself", "his", "how", "i", "if", "in", "into", "is", "isn't", "it", "its",
    "itself", "just", "me", "more", "most", "must", "my", "myself", "no", "nor",
    "not", "now", "of", "off", "on", "once", "only", "or", "other", "our", "ours",
    "ourselves", "out", "over", "own", "same", "shall", "she", "should", "shouldn't",
    "so", "some", "such", "than", "that", "the", "their", "theirs", "them",
    "themselves", "then", "there", "these", "they", "this", "those", "through",
    "to", "too", "under", "until", "up", "very", "was", "wasn't", "we", "were",
    "weren't", "what", "when", "where", "which", "while", "who", "whom", "why",
    "will", "with", "won't", "would", "wouldn't", "you", "your", "yours",
    "yourself", "yourselves",
    # Common resume/JD boilerplate words that dilute TF-IDF cosine similarity
    "ability", "applicant", "apply", "candidate", "company", "description",
    "duties", "equal", "experience", "including", "job", "join", "knowledge",
    "looking", "opportunity", "position", "preferred", "required", "requirements",
    "responsibilities", "role", "seeking", "strong", "team", "work", "working",
    "year", "years", "plus", "must", "well", "good", "also", "using", "used",
    "etc", "per", "may", "within", "across", "based", "new", "make", "like",
    "however", "ensure", "related", "various", "help", "support",
}

# Domain-aware symbols worth keeping in token stream (e.g., C++, C#, Node.js, CI/CD)
TECH_TOKEN_PATTERN = re.compile(
    r"(?:c\+\+|c#|f#|\.net|node\.js|react\.js|vue\.js|next\.js|express\.js|"
    r"scikit-learn|ci/cd|pl/sql|asp\.net|rest\s*api|objective-c|"
    r"[a-zA-Z][a-zA-Z0-9+#._/-]*[a-zA-Z0-9+#]|[a-zA-Z])",
    re.IGNORECASE,
)

# Short technical tokens that should NOT be stripped by min-length filters
PRESERVED_SHORT_TOKENS: Set[str] = {"c", "r", "go", "ai", "ml", "dl", "js", "ts", "db", "ui", "ux", "qa", "os", "ci", "cd"}

_STOP_WORDS_CACHE: Set[str] | None = None
_NLTK_LEMMATIZER = None
_NLTK_READY_CHECKED = False


def _ensure_nltk_resources() -> None:
    """Load NLTK resources if installed locally; fall back gracefully if offline."""
    global _STOP_WORDS_CACHE, _NLTK_LEMMATIZER, _NLTK_READY_CHECKED
    if _NLTK_READY_CHECKED:
        return
    _NLTK_READY_CHECKED = True

    combined_stops = set(FALLBACK_STOP_WORDS)
    try:
        import nltk
        from nltk.corpus import stopwords as nltk_stopwords
        from nltk.stem import WordNetLemmatizer

        try:
            nltk.data.find("corpora/stopwords")
            combined_stops.update(w.lower() for w in nltk_stopwords.words("english"))
        except LookupError:
            pass

        try:
            nltk.data.find("corpora/wordnet")
            _NLTK_LEMMATIZER = WordNetLemmatizer()
        except LookupError:
            _NLTK_LEMMATIZER = None
    except ImportError:
        _NLTK_LEMMATIZER = None

    _STOP_WORDS_CACHE = combined_stops


def get_stop_words() -> Set[str]:
    _ensure_nltk_resources()
    return _STOP_WORDS_CACHE or FALLBACK_STOP_WORDS


def normalize_whitespace(text: str) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def count_words(text: str) -> int:
    if not text:
        return 0
    return len(re.findall(r"\b[\w+#.-]+\b", text))


def tokenize_text(text: str, remove_stop_words: bool = True) -> List[str]:
    """Tokenize text while preserving important technical terms (C++, Node.js, CI/CD).

    Uses NLTK stopwords and WordNet lemmatization when corpora are available,
    and falls back safely to curated English stop words offline.
    """
    if not text:
        return []

    stop_words = get_stop_words() if remove_stop_words else set()
    cleaned = text.lower()
    # Replace URLs and email addresses so they don't pollute matching
    cleaned = re.sub(r"https?://\S+|www\.\S+", " ", cleaned)
    cleaned = re.sub(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b", " ", cleaned)

    # Try NLTK word_tokenize for standard word boundaries; fallback to tech regex
    raw_tokens: List[str] = []
    try:
        import nltk

        nltk.data.find("tokenizers/punkt")
        # Extract special tech tokens first via regex to prevent splitting c++, node.js
        raw_tokens = TECH_TOKEN_PATTERN.findall(cleaned)
    except (ImportError, LookupError):
        raw_tokens = TECH_TOKEN_PATTERN.findall(cleaned)

    processed: List[str] = []
    for token in raw_tokens:
        tok = token.strip("._-/,")
        if not tok:
            continue
        if tok.isdigit():
            continue
        if len(tok) == 1 and tok not in PRESERVED_SHORT_TOKENS:
            continue
        if remove_stop_words and tok in stop_words:
            continue
        if _NLTK_LEMMATIZER is not None and re.fullmatch(r"[a-z]+", tok) and len(tok) > 3:
            try:
                tok = _NLTK_LEMMATIZER.lemmatize(tok)
            except LookupError:
                pass
        if remove_stop_words and tok in stop_words:
            continue
        processed.append(tok)

    return processed


def preprocess_text(text: str) -> str:
    """Return a clean, stop-word-filtered, normalized text string for TF-IDF."""
    tokens = tokenize_text(text, remove_stop_words=True)
    return " ".join(tokens)


def get_preprocessing_backend() -> dict:
    """Report active NLP preprocessing capabilities for diagnostics/UI transparency."""
    _ensure_nltk_resources()
    nltk_stops = False
    nltk_punkt = False
    try:
        import nltk

        try:
            nltk.data.find("corpora/stopwords")
            nltk_stops = True
        except LookupError:
            pass
        try:
            nltk.data.find("tokenizers/punkt")
            nltk_punkt = True
        except LookupError:
            pass
    except ImportError:
        pass

    return {
        "nltk_stopwords": nltk_stops,
        "nltk_punkt": nltk_punkt,
        "lemmatizer_active": _NLTK_LEMMATIZER is not None,
        "stop_word_count": len(get_stop_words()),
    }
