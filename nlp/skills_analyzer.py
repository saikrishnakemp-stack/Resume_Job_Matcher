"""Skills extraction and comparison module."""

import re
from typing import Dict, List, Set, Tuple
from nlp.skills_dictionary import (
    SKILLS_BY_CATEGORY,
    get_flat_skills_map,
    get_skill_category_map,
)

# Pre-compile boundary-safe regex patterns for fast, accurate skill matching.
# Ambiguous single-letter skills (C, R) get special contextual patterns.
_COMPILED_SKILL_PATTERNS: Dict[str, List[re.Pattern]] = {}

# Contextual standalone patterns for C and R to avoid false positives
_STANDALONE_PATTERNS: Dict[str, List[re.Pattern]] = {
    "C": [
        # Matches "C," "C/" "C." "C)" "C and" "C programming" "in C " when uppercase C
        re.compile(r"(?:(?<=[\s,;/(\[])|(?<=^))C(?=[\s,;/)\].+]|$)(?!\+\+|#|\s*(?:drive|section|grade|suite))"),
        re.compile(r"\bc\s*/\s*c\+\+\b", re.IGNORECASE),
        re.compile(r"\bprogramming\s+in\s+c\b", re.IGNORECASE),
    ],
    "R": [
        re.compile(r"(?:(?<=[\s,;/(\[])|(?<=^))R(?=[\s,;/)\].]|$)(?!\s*(?:&|\d))"),
        re.compile(r"\bprogramming\s+in\s+r\b", re.IGNORECASE),
    ],
    "Java": [
        # Avoid matching "JavaScript" as "Java"
        re.compile(r"(?<![a-zA-Z0-9])java(?!script|\s*script)(?![a-zA-Z0-9])", re.IGNORECASE),
    ],
    "Go": [
        # Avoid matching common English verb "go" — require capitalized Go in skill context or golang
        re.compile(r"(?<![a-zA-Z0-9])(?:Golang|Go(?:\s*[,;/)]|\s+language|\s+developer|\s+programming))"),
        re.compile(r"\bgolang\b", re.IGNORECASE),
    ],
    "OS": [
        re.compile(r"\boperating\s+systems?\b", re.IGNORECASE),
    ],
}


def _compile_alias_pattern(alias: str) -> re.Pattern:
    escaped = re.escape(alias)
    # Use custom non-alphanumeric boundary so symbols like C++, C#, .NET, Node.js work properly
    return re.compile(rf"(?<![a-zA-Z0-9]){escaped}(?![a-zA-Z0-9])", re.IGNORECASE)


def _ensure_compiled() -> None:
    if _COMPILED_SKILL_PATTERNS:
        return

    flat_skills = get_flat_skills_map()
    for skill, aliases in flat_skills.items():
        patterns: List[re.Pattern] = []
        if skill in _STANDALONE_PATTERNS:
            patterns.extend(_STANDALONE_PATTERNS[skill])
        for alias in aliases:
            if skill == "Java" and alias.lower() == "java":
                continue
            if skill == "Go" and alias.lower() == "go":
                continue
            patterns.append(_compile_alias_pattern(alias))
        _COMPILED_SKILL_PATTERNS[skill] = patterns


def extract_skills(text: str) -> Set[str]:
    """Identify canonical technical skills present in the given text."""
    if not text or not text.strip():
        return set()

    _ensure_compiled()
    found: Set[str] = set()

    # Normalize hyphens/newlines lightly while keeping case for C / R / Go detection
    normalized = re.sub(r"[\t\r\n]+", " ", text)

    for skill, patterns in _COMPILED_SKILL_PATTERNS.items():
        for pattern in patterns:
            if pattern.search(normalized):
                found.add(skill)
                break

    return found


def analyze_skills(resume_text: str, jd_text: str) -> Dict:
    """Compare technical skills found in a resume vs a job description.

    Returns matching, missing, and additional skills, overall skill match rate,
    and per-category breakdown suitable for dashboard charts.
    """
    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(jd_text)

    matching = sorted(resume_skills & jd_skills, key=str.lower)
    missing = sorted(jd_skills - resume_skills, key=str.lower)
    additional = sorted(resume_skills - jd_skills, key=str.lower)

    if jd_skills:
        skill_match_rate = round((len(matching) / len(jd_skills)) * 100.0, 2)
    else:
        skill_match_rate = 0.0

    category_map = get_skill_category_map()
    breakdown: List[dict] = []
    for category in SKILLS_BY_CATEGORY.keys():
        cat_jd = sorted(s for s in jd_skills if category_map.get(s) == category)
        cat_match = sorted(s for s in matching if category_map.get(s) == category)
        cat_miss = sorted(s for s in missing if category_map.get(s) == category)
        cat_add = sorted(s for s in additional if category_map.get(s) == category)
        if cat_jd or cat_add:
            breakdown.append(
                {
                    "category": category,
                    "required_count": len(cat_jd),
                    "matching_count": len(cat_match),
                    "missing_count": len(cat_miss),
                    "additional_count": len(cat_add),
                    "matching": cat_match,
                    "missing": cat_miss,
                    "additional": cat_add,
                }
            )

    return {
        "resume_skills": sorted(resume_skills),
        "jd_skills": sorted(jd_skills),
        "matching_skills": matching,
        "missing_skills": missing,
        "additional_skills": additional,
        "skill_match_rate": skill_match_rate,
        "total_required_skills": len(jd_skills),
        "total_matching_skills": len(matching),
        "total_missing_skills": len(missing),
        "total_additional_skills": len(additional),
        "category_breakdown": breakdown,
    }


def get_supported_skills_summary() -> Tuple[int, Dict[str, List[str]]]:
    """Return total skill count and canonical names grouped by category."""
    grouped = {cat: sorted(skills.keys()) for cat, skills in SKILLS_BY_CATEGORY.items()}
    total = sum(len(v) for v in grouped.values())
    return total, grouped
