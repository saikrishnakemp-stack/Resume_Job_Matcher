"""TF-IDF Vectorization and Cosine Similarity matching engine."""

from typing import Dict, List
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from nlp.text_preprocessor import preprocess_text, tokenize_text, count_words
from nlp.skills_analyzer import analyze_skills

SCORE_DISCLAIMER = (
    "This similarity score measures lexical and textual alignment between your resume "
    "and the job description using TF-IDF vectorization and cosine similarity. "
    "It does NOT represent your actual probability of being shortlisted or hired."
)


def _extract_top_terms(
    feature_names: np.ndarray,
    resume_vec: np.ndarray,
    jd_vec: np.ndarray,
    limit: int = 12,
) -> tuple[List[dict], List[dict]]:
    """Extract highest-weighted overlapping terms and missing JD terms."""
    matching_terms: List[tuple[str, float]] = []
    missing_terms: List[tuple[str, float]] = []

    for idx, term in enumerate(feature_names):
        r_weight = float(resume_vec[idx])
        j_weight = float(jd_vec[idx])
        if j_weight <= 0:
            continue
        if r_weight > 0:
            # Combined relevance score favoring terms strong in both documents
            combined = round((r_weight * j_weight) ** 0.5, 4)
            matching_terms.append((term, combined))
        else:
            missing_terms.append((term, round(j_weight, 4)))

    matching_terms.sort(key=lambda x: x[1], reverse=True)
    missing_terms.sort(key=lambda x: x[1], reverse=True)

    return (
        [{"term": t, "weight": w} for t, w in matching_terms[:limit]],
        [{"term": t, "weight": w} for t, w in missing_terms[:limit]],
    )


def compute_match_analysis(resume_text: str, jd_text: str) -> Dict:
    """Run complete NLP matching pipeline between a resume and job description.

    Steps:
    1. Preprocess both documents (normalize, tokenize, remove stop words, lemmatize).
    2. Vectorize with TF-IDF (unigrams + bigrams, sublinear term frequency).
    3. Compute cosine similarity in [0, 100].
    4. Extract top overlapping and missing weighted terms.
    5. Run categorized skills analysis.
    """
    resume_clean = preprocess_text(resume_text)
    jd_clean = preprocess_text(jd_text)

    resume_tokens = tokenize_text(resume_text, remove_stop_words=True)
    jd_tokens = tokenize_text(jd_text, remove_stop_words=True)

    resume_word_count = count_words(resume_text)
    jd_word_count = count_words(jd_text)

    similarity_score = 0.0
    top_matching_terms: List[dict] = []
    top_missing_terms: List[dict] = []

    if resume_clean and jd_clean:
        # Preserve technical tokens containing +, #, ., / such as c++, c#, node.js, ci/cd
        vectorizer = TfidfVectorizer(
            token_pattern=r"(?u)\b[a-zA-Z0-9][a-zA-Z0-9+#._/-]*\b|c\+\+|c#",
            ngram_range=(1, 2),
            sublinear_tf=True,
            min_df=1,
            max_features=3000,
        )
        try:
            tfidf_matrix = vectorizer.fit_transform([resume_clean, jd_clean])
            cos_sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            similarity_score = round(float(np.clip(cos_sim * 100.0, 0.0, 100.0)), 2)

            feature_names = vectorizer.get_feature_names_out()
            resume_vec = tfidf_matrix[0].toarray().ravel()
            jd_vec = tfidf_matrix[1].toarray().ravel()

            top_matching_terms, top_missing_terms = _extract_top_terms(
                feature_names, resume_vec, jd_vec, limit=12
            )
        except ValueError:
            similarity_score = 0.0

    skills_result = analyze_skills(resume_text, jd_text)

    return {
        "similarity_score": similarity_score,
        "resume_word_count": resume_word_count,
        "jd_word_count": jd_word_count,
        "resume_unique_tokens": len(set(resume_tokens)),
        "jd_unique_tokens": len(set(jd_tokens)),
        "top_matching_terms": top_matching_terms,
        "top_missing_terms": top_missing_terms,
        "skills": skills_result,
        "disclaimer": SCORE_DISCLAIMER,
    }
