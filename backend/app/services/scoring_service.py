"""Backend compatibility score calculation and output normalization."""

from app.models.analysis import (
    CompatibilityScore,
    GeminiAnalysisOutput,
    KeywordAnalysis,
)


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


def normalize_gemini_output(raw: GeminiAnalysisOutput) -> GeminiAnalysisOutput:
    """Clean and deduplicate fields returned by Gemini before scoring."""
    req_matched, req_missing = remove_overlap(
        raw.required_skills_matched, raw.required_skills_missing
    )
    pref_matched, pref_missing = remove_overlap(
        raw.preferred_skills_matched, raw.preferred_skills_missing
    )

    return GeminiAnalysisOutput(
        matching_skills=raw.matching_skills,
        required_skills_matched=req_matched,
        required_skills_missing=req_missing,
        preferred_skills_matched=pref_matched,
        preferred_skills_missing=pref_missing,
        keyword_analysis=normalize_keywords(raw.keyword_analysis),
        resume_strengths=raw.resume_strengths,
        improvement_recommendations=raw.improvement_recommendations,
        overall_summary=raw.overall_summary.strip(),
        top_three_priorities=deduplicate_clean(raw.top_three_priorities)[:3],
    )
