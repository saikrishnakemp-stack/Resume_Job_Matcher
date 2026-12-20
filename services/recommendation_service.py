"""Generate actionable, honest resume improvement recommendations from NLP results."""

from typing import List


def generate_recommendations(
    similarity_score: float,
    skills_result: dict,
    top_missing_terms: List[dict],
    resume_word_count: int,
    jd_word_count: int,
    extraction_status: str = "success",
) -> List[dict]:
    """Return structured improvement recommendations strictly derived from analysis metrics."""
    recommendations: List[dict] = []

    matching_skills = skills_result.get("matching_skills", [])
    missing_skills = skills_result.get("missing_skills", [])
    additional_skills = skills_result.get("additional_skills", [])
    skill_match_rate = skills_result.get("skill_match_rate", 0.0)
    total_required = skills_result.get("total_required_skills", 0)

    # 1. Extraction warning
    if extraction_status == "low_text":
        recommendations.append(
            {
                "priority": "high",
                "title": "Improve PDF Text Readability",
                "description": (
                    "Only a small amount of selectable text was extracted from your PDF. "
                    "Avoid embedding text inside images, icons, or multi-column graphic templates "
                    "so both parsers and recruiters can read your full profile."
                ),
            }
        )

    # 2. Missing required skills
    if missing_skills:
        top_missing_str = ", ".join(missing_skills[:6])
        extra_note = (
            f" (plus {len(missing_skills) - 6} more)"
            if len(missing_skills) > 6
            else ""
        )
        recommendations.append(
            {
                "priority": "high",
                "title": "Address Key Skill Gaps",
                "description": (
                    f"The job description references {len(missing_skills)} skill(s) not detected in your resume, "
                    f"including: {top_missing_str}{extra_note}. If you genuinely have hands-on experience "
                    "with any of these, add them explicitly to your Skills and Project sections."
                ),
            }
        )

    # 3. Overall textual alignment feedback
    if similarity_score < 30:
        recommendations.append(
            {
                "priority": "high",
                "title": "Tailor Language to the Job Description",
                "description": (
                    "Your overall textual alignment is relatively low. Mirror the role's exact phrasing "
                    "for core responsibilities, frameworks, and project outcomes—while staying strictly "
                    "truthful about your experience."
                ),
            }
        )
    elif similarity_score < 60:
        recommendations.append(
            {
                "priority": "medium",
                "title": "Strengthen Role-Specific Context",
                "description": (
                    "Your resume has moderate overlap with the target role. Expand bullet points under "
                    "your projects and experience to connect matching tools with measurable results "
                    "(metrics, latency improvements, users impacted, etc.)."
                ),
            }
        )
    else:
        recommendations.append(
            {
                "priority": "low",
                "title": "Strong Lexical Alignment Detected",
                "description": (
                    "Your resume shares strong textual alignment with this job description. "
                    "Focus next on verifying clarity, formatting, and quantifying your impact "
                    "ahead of interviews."
                ),
            }
        )

    # 4. Missing high-weight TF-IDF terms
    non_skill_terms = [
        item["term"]
        for item in top_missing_terms
        if item["term"].lower() not in {s.lower() for s in missing_skills}
    ]
    if non_skill_terms:
        sample_terms = ", ".join(non_skill_terms[:6])
        recommendations.append(
            {
                "priority": "medium",
                "title": "Consider Relevant Domain Terminology",
                "description": (
                    f"High-importance terms in the job description that do not appear in your resume include: "
                    f"{sample_terms}. Where accurate, incorporate these concepts naturally into your summary "
                    "or experience descriptions."
                ),
            }
        )

    # 5. Skill match rate / JD skills note
    if total_required == 0:
        recommendations.append(
            {
                "priority": "low",
                "title": "No Tracked Technical Skills Found in JD",
                "description": (
                    "This job description did not mention technical skills from the current dictionary. "
                    "Review the TF-IDF keyword overlap section below to evaluate alignment, or paste "
                    "the full technical requirements section."
                ),
            }
        )
    elif skill_match_rate >= 80 and matching_skills:
        recommendations.append(
            {
                "priority": "low",
                "title": "Highlight Matched Strengths Early",
                "description": (
                    f"You match {len(matching_skills)} of {total_required} identified skills "
                    f"({skill_match_rate:.0f}%). Place these prominently near the top of your resume "
                    "in a concise summary or core competencies bar."
                ),
            }
        )

    # 6. Additional skills curation
    if len(additional_skills) > 8:
        recommendations.append(
            {
                "priority": "low",
                "title": "Prioritize Most Relevant Skills",
                "description": (
                    f"Your resume lists {len(additional_skills)} additional skills not mentioned in this JD. "
                    "Keep relevant transferable skills, but consider trimming unrelated ones so reviewers "
                    "immediately see your strongest fit."
                ),
            }
        )

    # 7. Resume length check
    if resume_word_count < 180:
        recommendations.append(
            {
                "priority": "medium",
                "title": "Expand Technical Detail",
                "description": (
                    f"Your resume contains about {resume_word_count} words, which is quite brief. "
                    "Adding concise project descriptions, tech stacks, and measurable outcomes can "
                    "improve both recruiter clarity and matching accuracy."
                ),
            }
        )
    elif resume_word_count > 1200:
        recommendations.append(
            {
                "priority": "low",
                "title": "Keep Your Resume Concise",
                "description": (
                    f"Your resume is approximately {resume_word_count} words long. For most campus "
                    "and early-to-mid-career roles, tightening content to 1–2 focused pages improves "
                    "readability."
                ),
            }
        )

    return recommendations
