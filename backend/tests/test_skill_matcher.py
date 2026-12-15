"""Automated tests for deterministic skill extraction, matching, and score reproducibility."""

from unittest.mock import patch
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.models.analysis import (
    GeminiQualitativeOutput,
    ImprovementRecommendations,
    ResumeStrengths,
    SkillMatch,
)
from app.services.scoring_service import build_verified_analysis, calculate_compatibility_score
from app.services.skill_matcher import (
    extract_soft_skills,
    extract_technical_skills,
    match_resume_to_job_description,
    split_job_description_sections,
)
from tests.test_api import make_pdf_bytes

client = TestClient(app)


def test_aliases_resolve_to_canonical_skills():
    jd = """
    Required Skills:
    - Python3, PostgreSQL, RESTful APIs, OOP, Docker
    Preferred Skills:
    - k8s, Amazon Web Services, ReactJS
    """
    resume = """
    Experience:
    Built backend microservices using Python, Postgres, and REST API design.
    Applied object oriented programming and containerization in local dev.
    """
    result = match_resume_to_job_description(resume, jd)

    assert result.required_skills == [
        "Python",
        "PostgreSQL",
        "REST APIs",
        "Object-Oriented Programming",
        "Docker",
    ]
    assert result.preferred_skills == ["Kubernetes", "AWS", "React"]
    assert result.required_matched == [
        "Python",
        "PostgreSQL",
        "REST APIs",
        "Object-Oriented Programming",
        "Docker",
    ]
    assert result.required_missing == []
    assert result.preferred_matched == []
    assert result.preferred_missing == ["Kubernetes", "AWS", "React"]


def test_no_false_substring_matches():
    # JavaScript must not trigger Java; PostgreSQL must not trigger SQL;
    # Node.js must not trigger JavaScript (.js); reactive must not trigger React;
    # "Go to" must not trigger Go language.
    resume = (
        "Built a reactive web dashboard using Node.js, PostgreSQL, and MySQL. "
        "Go to my portfolio for details."
    )
    skills = extract_technical_skills(resume)

    assert "Node.js" in skills
    assert "PostgreSQL" in skills
    assert "MySQL" in skills
    assert "Java" not in skills
    assert "JavaScript" not in skills
    assert "SQL" not in skills
    assert "React" not in skills
    assert "Go" not in skills


def test_go_language_matches_safely():
    assert "Go" in extract_technical_skills("Backend skills: Python, Go, Docker")
    assert "Go" in extract_technical_skills("Experience with Golang microservices")
    assert "Go" not in extract_technical_skills("We go fast and ship daily.")


def test_required_vs_preferred_section_splitting():
    jd = """
    Must Have:
    Python, FastAPI, SQL
    Nice to Have:
    Docker, AWS
    Experience with Redis is a plus.
    """
    req_text, pref_text = split_job_description_sections(jd)
    assert "Python" in req_text
    assert "Docker" in pref_text
    assert "Redis" in pref_text


def test_soft_skills_separated_from_technical_scoring():
    jd = """
    Required: Python, FastAPI, Communication, Problem-Solving, Teamwork.
    Preferred: Docker.
    """
    resume = "Skills: Python, FastAPI."
    result = match_resume_to_job_description(resume, jd)

    assert result.required_skills == ["Python", "FastAPI"]
    assert result.preferred_skills == ["Docker"]
    assert "Communication" in result.soft_skills_in_jd
    assert "Problem-Solving" in result.soft_skills_in_jd
    assert "Teamwork" in extract_soft_skills(jd)

    # Score uses ONLY technical skills: 2/2 required (70%) + 0/1 preferred (0%) = 70
    score = calculate_compatibility_score(
        result.required_matched,
        result.required_missing,
        result.preferred_matched,
        result.preferred_missing,
    )
    assert score.score == 70


def test_gemini_cannot_alter_counts_or_hallucinate_matched_skills():
    jd = "Required: Python, FastAPI, PostgreSQL. Preferred: Docker."
    resume = "Built REST services in Python and FastAPI."
    skill_match = match_resume_to_job_description(resume, jd)

    # Simulate Gemini trying to inject 'PostgreSQL' (missing!) and omitting 'FastAPI'
    hallucinated_qualitative = GeminiQualitativeOutput(
        matching_skills=[
            SkillMatch(skill="Python", reason="Python appears in resume."),
            SkillMatch(skill="PostgreSQL", reason="Hallucinated match."),
        ],
        resume_strengths=ResumeStrengths(
            relevant_projects=["REST service"],
            technical_skills=["Python", "FastAPI", "PostgreSQL"],
            internships_and_certifications=[],
            relevant_achievements=[],
        ),
        improvement_recommendations=ImprovementRecommendations(
            general_suggestions=["Add database details."],
            project_description_suggestions=[],
            technical_skill_highlights=[],
            missing_experience_suggestions=[],
        ),
        overall_summary="Solid Python and FastAPI match.",
        top_three_priorities=["Learn PostgreSQL", "Learn Docker", "Add metrics"],
    )

    verified = build_verified_analysis(skill_match, hallucinated_qualitative)

    matched_names = [item.skill for item in verified.matching_skills]
    assert matched_names == ["Python", "FastAPI"]
    assert verified.required_skills_missing == ["PostgreSQL"]
    assert verified.preferred_skills_missing == ["Docker"]
    assert "PostgreSQL" not in verified.resume_strengths.technical_skills


def test_identical_inputs_produce_identical_scores_even_if_gemini_wording_varies(
    monkeypatch, user_a_headers
):
    monkeypatch.setattr(settings, "gemini_api_key", "fake-test-key-for-mock")
    jd = (
        "Required: Python, FastAPI, SQL, REST APIs, Git, Object-Oriented Programming. "
        "Preferred: Docker, AWS."
    )
    pdf_bytes = make_pdf_bytes(
        "Candidate Resume\nSkills: Python, FastAPI, SQL, RESTful APIs, Git"
    )

    qualitative_run_1 = GeminiQualitativeOutput(
        matching_skills=[
            SkillMatch(skill="Python", reason="Used Python for backend APIs."),
        ],
        resume_strengths=ResumeStrengths(
            relevant_projects=["API project"],
            technical_skills=["Python", "FastAPI"],
            internships_and_certifications=[],
            relevant_achievements=[],
        ),
        improvement_recommendations=ImprovementRecommendations(
            general_suggestions=["Mention OOP patterns."],
            project_description_suggestions=[],
            technical_skill_highlights=[],
            missing_experience_suggestions=[],
        ),
        overall_summary="Summary run 1.",
        top_three_priorities=["OOP", "Docker", "AWS"],
    )
    qualitative_run_2 = GeminiQualitativeOutput(
        matching_skills=[
            SkillMatch(skill="Python", reason="Different explanation wording."),
            SkillMatch(skill="Docker", reason="Should be ignored since missing."),
        ],
        resume_strengths=ResumeStrengths(
            relevant_projects=["API project"],
            technical_skills=["Python", "Docker"],
            internships_and_certifications=[],
            relevant_achievements=[],
        ),
        improvement_recommendations=ImprovementRecommendations(
            general_suggestions=["Different suggestion wording."],
            project_description_suggestions=[],
            technical_skill_highlights=[],
            missing_experience_suggestions=[],
        ),
        overall_summary="Summary run 2.",
        top_three_priorities=["Highlight OOP", "Try Docker", "Explore AWS"],
    )

    with patch(
        "app.services.gemini_service._call_gemini_sync",
        side_effect=[qualitative_run_1, qualitative_run_2],
    ):
        resp_1 = client.post(
            "/api/analyze",
            headers=user_a_headers,
            files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": jd, "job_role": "Junior Python Developer"},
        )
        resp_2 = client.post(
            "/api/analyze",
            headers=user_a_headers,
            files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": jd, "job_role": "Junior Python Developer"},
        )

    assert resp_1.status_code == 200
    assert resp_2.status_code == 200
    d1 = resp_1.json()
    d2 = resp_2.json()

    # Numerical scores, matched/missing lists, and keyword coverage are 100% identical
    assert d1["compatibility"] == d2["compatibility"]
    # 5/6 required (58.33) + 0/2 preferred (0) = 58
    assert d1["compatibility"]["score"] == 58
    assert [m["skill"] for m in d1["matching_skills"]] == [
        m["skill"] for m in d2["matching_skills"]
    ]
    assert d1["missing_skills"] == d2["missing_skills"]
    assert d1["keyword_analysis"] == d2["keyword_analysis"]
    # Qualitative summaries still preserve Gemini's output
    assert d1["overall_summary"] == "Summary run 1."
    assert d2["overall_summary"] == "Summary run 2."
