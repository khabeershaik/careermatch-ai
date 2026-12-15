"""Backend compatibility score calculation and deterministic result assembly."""

from app.models.analysis import (
    CompatibilityScore,
    GeminiAnalysisOutput,
    GeminiQualitativeOutput,
    KeywordAnalysis,
    ResumeStrengths,
    SkillMatch,
)
from app.services.skill_matcher import DeterministicSkillMatch


def deduplicate_clean(items: list[str]) -> list[str]:
    """Strip whitespace and remove case-insensitive duplicates while keeping order."""
    seen: set[str] = set()
    cleaned: list[str] = []
    for item in items:
        text = item.strip()
        if not text:
            continue
        key = text.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(text)
    return cleaned


def remove_overlap(matched: list[str], missing: list[str]) -> tuple[list[str], list[str]]:
    """Ensure no skill appears in both matched and missing lists."""
    clean_matched = deduplicate_clean(matched)
    matched_keys = {item.lower() for item in clean_matched}
    clean_missing = [
        item for item in deduplicate_clean(missing) if item.lower() not in matched_keys
    ]
    return clean_matched, clean_missing


def calculate_compatibility_score(
    required_matched: list[str],
    required_missing: list[str],
    preferred_matched: list[str],
    preferred_missing: list[str],
) -> CompatibilityScore:
    """Calculate an explainable integer compatibility score (0-100) in Python.

    Weights:
    - Required skills: 70%
    - Preferred skills: 30%
    If one category is absent from the job description, its weight is
    redistributed to the available category. Empty categories are handled safely.
    """
    req_matched, req_missing = remove_overlap(required_matched, required_missing)
    pref_matched, pref_missing = remove_overlap(preferred_matched, preferred_missing)

    req_total = len(req_matched) + len(req_missing)
    pref_total = len(pref_matched) + len(pref_missing)

    req_coverage = round((len(req_matched) / req_total) * 100) if req_total > 0 else 0
    pref_coverage = round((len(pref_matched) / pref_total) * 100) if pref_total > 0 else 0

    if req_total > 0 and pref_total > 0:
        req_weight = 70
        pref_weight = 30
        raw_score = (len(req_matched) / req_total) * 70 + (
            len(pref_matched) / pref_total
        ) * 30
    elif req_total > 0:
        req_weight = 100
        pref_weight = 0
        raw_score = (len(req_matched) / req_total) * 100
    elif pref_total > 0:
        req_weight = 0
        pref_weight = 100
        raw_score = (len(pref_matched) / pref_total) * 100
    else:
        req_weight = 0
        pref_weight = 0
        raw_score = 0

    clamped_score = max(0, min(100, int(round(raw_score))))

    return CompatibilityScore(
        score=clamped_score,
        required_matched_count=len(req_matched),
        required_total_count=req_total,
        required_coverage_percentage=max(0, min(100, req_coverage)),
        required_weight_applied=req_weight,
        preferred_matched_count=len(pref_matched),
        preferred_total_count=len(pref_matched) + len(pref_missing),
        preferred_coverage_percentage=max(0, min(100, pref_coverage)),
        preferred_weight_applied=pref_weight,
    )


def normalize_keywords(keyword_analysis: KeywordAnalysis) -> KeywordAnalysis:
    """Deduplicate keyword lists and compute a consistent coverage percentage."""
    matched, missing = remove_overlap(
        keyword_analysis.matched_keywords,
        keyword_analysis.missing_keywords,
    )
    important = deduplicate_clean(
        keyword_analysis.important_keywords + matched + missing
    )

    if important:
        coverage = round((len(matched) / len(important)) * 100)
    else:
        coverage = 0

    return KeywordAnalysis(
        important_keywords=important,
        matched_keywords=matched,
        missing_keywords=missing,
        coverage_percentage=max(0, min(100, coverage)),
    )


def build_verified_analysis(
    skill_match: DeterministicSkillMatch,
    qualitative: GeminiQualitativeOutput,
) -> GeminiAnalysisOutput:
    """Combine Python's deterministic skill match with Gemini's qualitative insights.

    Ensures Gemini cannot add unverified matched skills or alter skill counts.
    """
    reason_by_skill: dict[str, str] = {}
    for entry in qualitative.matching_skills:
        skill_key = entry.skill.strip().lower()
        reason_text = entry.reason.strip()
        if skill_key and reason_text and skill_key not in reason_by_skill:
            reason_by_skill[skill_key] = reason_text

    verified_matching_skills = [
        SkillMatch(
            skill=skill_name,
            reason=reason_by_skill.get(
                skill_name.lower(),
                "Explicitly demonstrated in the uploaded resume text.",
            ),
        )
        for skill_name in skill_match.all_matched_technical
    ]

    missing_lower = {s.lower() for s in skill_match.all_missing_technical}
    filtered_tech_strengths = [
        skill
        for skill in deduplicate_clean(qualitative.resume_strengths.technical_skills)
        if skill.lower() not in missing_lower
    ]
    if not filtered_tech_strengths and skill_match.all_matched_technical:
        filtered_tech_strengths = list(skill_match.all_matched_technical)

    sanitized_strengths = ResumeStrengths(
        relevant_projects=deduplicate_clean(qualitative.resume_strengths.relevant_projects),
        technical_skills=filtered_tech_strengths,
        internships_and_certifications=deduplicate_clean(
            qualitative.resume_strengths.internships_and_certifications
        ),
        relevant_achievements=deduplicate_clean(
            qualitative.resume_strengths.relevant_achievements
        ),
    )

    return GeminiAnalysisOutput(
        matching_skills=verified_matching_skills,
        required_skills_matched=list(skill_match.required_matched),
        required_skills_missing=list(skill_match.required_missing),
        preferred_skills_matched=list(skill_match.preferred_matched),
        preferred_skills_missing=list(skill_match.preferred_missing),
        keyword_analysis=KeywordAnalysis(
            important_keywords=list(skill_match.important_keywords),
            matched_keywords=list(skill_match.matched_keywords),
            missing_keywords=list(skill_match.missing_keywords),
            coverage_percentage=skill_match.keyword_coverage_percentage,
        ),
        resume_strengths=sanitized_strengths,
        improvement_recommendations=qualitative.improvement_recommendations,
        overall_summary=qualitative.overall_summary.strip(),
        top_three_priorities=deduplicate_clean(qualitative.top_three_priorities)[:3],
    )
