"""Deterministic skill extraction and resume matching engine.

Separates technical skills from soft skills, normalizes aliases to canonical
skill names, and uses safe token-boundary regexes to prevent substring false
positives (e.g., 'java' will not match 'javascript', 'sql' will not match
'postgresql', and 'js' will not match '.js' inside 'Node.js').
"""

from dataclasses import dataclass
import re
from typing import Iterable


@dataclass(frozen=True)
class SkillDefinition:
    """Canonical technical skill entry with case-insensitive and optional case-sensitive aliases."""

    canonical_name: str
    category: str
    aliases: tuple[str, ...]
    case_sensitive_aliases: tuple[str, ...] = ()


# Extensible canonical dictionary of technical skills and common aliases.
TECHNICAL_SKILL_DEFINITIONS: tuple[SkillDefinition, ...] = (
    # Programming Languages
    SkillDefinition("Python", "Language", ("python", "python3")),
    SkillDefinition("JavaScript", "Language", ("javascript", "ecmascript", "js")),
    SkillDefinition("TypeScript", "Language", ("typescript", "ts")),
    SkillDefinition("Java", "Language", ("java",)),
    SkillDefinition("C++", "Language", ("c++", "cpp")),
    SkillDefinition("C#", "Language", ("c#", "csharp")),
    SkillDefinition("C", "Language", ("c programming", "c language")),
    SkillDefinition("Go", "Language", ("golang",), case_sensitive_aliases=("Go",)),
    SkillDefinition("Rust", "Language", ("rust",)),
    SkillDefinition("PHP", "Language", ("php",)),
    SkillDefinition("Ruby", "Language", ("ruby",)),
    SkillDefinition("Swift", "Language", ("swift",)),
    SkillDefinition("Kotlin", "Language", ("kotlin",)),
    SkillDefinition("SQL", "Language", ("sql", "t-sql", "pl/sql")),
    SkillDefinition("HTML", "Language", ("html", "html5")),
    SkillDefinition("CSS", "Language", ("css", "css3")),
    SkillDefinition("Bash", "Language", ("bash", "shell scripting", "shell script")),
    # Backend & API Frameworks
    SkillDefinition("FastAPI", "Backend", ("fastapi", "fast api")),
    SkillDefinition("Django", "Backend", ("django",)),
    SkillDefinition("Flask", "Backend", ("flask",)),
    SkillDefinition("Node.js", "Backend", ("node.js", "nodejs", "node js")),
    SkillDefinition("Express.js", "Backend", ("express.js", "expressjs", "express js")),
    SkillDefinition("Spring Boot", "Backend", ("spring boot", "springboot")),
    SkillDefinition(
        "REST APIs",
        "Backend",
        ("rest apis", "rest api", "restful apis", "restful api", "restful services"),
    ),
    SkillDefinition("GraphQL", "Backend", ("graphql",)),
    SkillDefinition("gRPC", "Backend", ("grpc",)),
    SkillDefinition("WebSockets", "Backend", ("websockets", "websocket")),
    SkillDefinition(
        "Microservices",
        "Backend",
        ("microservices", "microservice architecture", "microservices architecture"),
    ),
    # Frontend & UI
    SkillDefinition("React", "Frontend", ("react", "react.js", "reactjs")),
    SkillDefinition("Next.js", "Frontend", ("next.js", "nextjs")),
    SkillDefinition("Vue.js", "Frontend", ("vue.js", "vuejs", "vue")),
    SkillDefinition("Angular", "Frontend", ("angular", "angularjs")),
    SkillDefinition("Tailwind CSS", "Frontend", ("tailwind css", "tailwindcss", "tailwind")),
    SkillDefinition("Redux", "Frontend", ("redux",)),
    SkillDefinition("Vite", "Frontend", ("vite",)),
    # Databases & ORM
    SkillDefinition("PostgreSQL", "Database", ("postgresql", "postgres")),
    SkillDefinition("MySQL", "Database", ("mysql",)),
    SkillDefinition("SQLite", "Database", ("sqlite", "sqlite3")),
    SkillDefinition("MongoDB", "Database", ("mongodb", "mongo")),
    SkillDefinition("Redis", "Database", ("redis",)),
    SkillDefinition("Supabase", "Database", ("supabase",)),
    SkillDefinition("Firebase", "Database", ("firebase",)),
    SkillDefinition("SQLAlchemy", "Database", ("sqlalchemy",)),
    SkillDefinition("Prisma", "Database", ("prisma",)),
    SkillDefinition(
        "Database Management",
        "Database",
        (
            "database management",
            "database design",
            "relational databases",
            "relational database",
            "rdbms",
            "dbms",
        ),
    ),
    # Data, AI & ML
    SkillDefinition("Machine Learning", "AI/ML", ("machine learning",)),
    SkillDefinition("Deep Learning", "AI/ML", ("deep learning",)),
    SkillDefinition("PyTorch", "AI/ML", ("pytorch",)),
    SkillDefinition("TensorFlow", "AI/ML", ("tensorflow",)),
    SkillDefinition("scikit-learn", "AI/ML", ("scikit-learn", "sklearn")),
    SkillDefinition("Pandas", "AI/ML", ("pandas",)),
    SkillDefinition("NumPy", "AI/ML", ("numpy",)),
    SkillDefinition("Data Analysis", "AI/ML", ("data analysis", "data analytics")),
    SkillDefinition(
        "Generative AI",
        "AI/ML",
        (
            "generative ai",
            "genai",
            "llm",
            "llms",
            "large language models",
            "large language model",
            "gemini api",
            "openai api",
        ),
    ),
    SkillDefinition("NLP", "AI/ML", ("nlp", "natural language processing")),
    # Cloud, DevOps & Tooling
    SkillDefinition("Docker", "Cloud/DevOps", ("docker", "containerization")),
    SkillDefinition("Kubernetes", "Cloud/DevOps", ("kubernetes", "k8s")),
    SkillDefinition("AWS", "Cloud/DevOps", ("aws", "amazon web services")),
    SkillDefinition(
        "Google Cloud",
        "Cloud/DevOps",
        ("gcp", "google cloud", "google cloud platform"),
    ),
    SkillDefinition("Azure", "Cloud/DevOps", ("azure", "microsoft azure")),
    SkillDefinition(
        "Cloud Deployment",
        "Cloud/DevOps",
        ("cloud deployment", "cloud computing", "cloud infrastructure"),
    ),
    SkillDefinition(
        "CI/CD",
        "Cloud/DevOps",
        ("ci/cd", "ci / cd", "continuous integration", "github actions", "jenkins", "gitlab ci"),
    ),
    SkillDefinition("Git", "Tooling", ("git", "github", "gitlab")),
    SkillDefinition("Linux", "Cloud/DevOps", ("linux", "ubuntu")),
    SkillDefinition("Terraform", "Cloud/DevOps", ("terraform",)),
    SkillDefinition("Nginx", "Cloud/DevOps", ("nginx",)),
    # Testing & Engineering Practices
    SkillDefinition("Pytest", "Testing", ("pytest",)),
    SkillDefinition("Jest", "Testing", ("jest",)),
    SkillDefinition(
        "Unit Testing",
        "Testing",
        ("unit testing", "unit tests", "automated testing", "integration testing"),
    ),
    SkillDefinition("Debugging", "Engineering", ("debugging", "troubleshooting")),
    SkillDefinition(
        "Data Structures & Algorithms",
        "CS Fundamentals",
        (
            "data structures and algorithms",
            "data structures & algorithms",
            "data structures",
            "algorithms",
            "dsa",
        ),
    ),
    SkillDefinition(
        "Object-Oriented Programming",
        "CS Fundamentals",
        ("object-oriented programming", "object oriented programming", "oop", "oops"),
    ),
    SkillDefinition("System Design", "CS Fundamentals", ("system design",)),
    SkillDefinition("Agile", "Methodology", ("agile", "scrum")),
)

# Soft skills are tracked separately and excluded from technical compatibility scoring.
SOFT_SKILL_DEFINITIONS: dict[str, tuple[str, ...]] = {
    "Communication": ("communication", "written communication", "verbal communication"),
    "Problem-Solving": ("problem-solving", "problem solving"),
    "Teamwork": ("teamwork", "collaboration", "cross-functional collaboration"),
    "Leadership": ("leadership", "mentoring"),
    "Time Management": ("time management",),
    "Adaptability": ("adaptability",),
}

_INLINE_SECTION_SPLIT_RE = re.compile(
    r"(?i)(?=(?:preferred(?:\s+(?:skills|qualifications|experience))?\s*[:\-]"
    r"|nice[\s-]+to[\s-]+have(?:\s+(?:skills|qualifications))?\s*[:\-]?"
    r"|good[\s-]+to[\s-]+have(?:\s+(?:skills|qualifications))?\s*[:\-]?"
    r"|bonus(?:\s+(?:skills|qualifications|points))?\s*[:\-]?"
    r"|required(?:\s+(?:skills|qualifications|experience))?\s*[:\-]"
    r"|requirements?\s*[:\-]"
    r"|must[\s-]+have(?:\s+(?:skills|qualifications))?\s*[:\-]))"
)

_PREFERRED_HEADER_RE = re.compile(
    r"^\s*(?:preferred(?:\s+(?:skills|qualifications|experience))?\s*[:\-]?"
    r"|nice[\s-]+to[\s-]+have(?:\s+(?:skills|qualifications))?\s*[:\-]?"
    r"|good[\s-]+to[\s-]+have(?:\s+(?:skills|qualifications))?\s*[:\-]?"
    r"|bonus(?:\s+(?:skills|qualifications|points))?\s*[:\-]?"
    r"|optional(?:\s+skills)?\s*[:\-])",
    re.IGNORECASE,
)

_REQUIRED_HEADER_RE = re.compile(
    r"^\s*(?:required(?:\s+(?:skills|qualifications|experience))?\s*[:\-]?"
    r"|requirements?\s*[:\-]?"
    r"|must[\s-]+have(?:\s+(?:skills|qualifications))?\s*[:\-]?"
    r"|core\s+skills\s*[:\-]?"
    r"|qualifications\s*[:\-]?"
    r"|minimum\s+qualifications\s*[:\-]?)",
    re.IGNORECASE,
)

_PREFERRED_SENTENCE_HINT_RE = re.compile(
    r"(?i)\b(?:is\s+a\s+plus|would\s+be\s+a\s+(?:plus|bonus)|is\s+preferred|nice\s+to\s+have)\b"
)


@dataclass(frozen=True)
class DeterministicSkillMatch:
    """Complete deterministic extraction and matching output."""

    required_skills: list[str]
    preferred_skills: list[str]
    required_matched: list[str]
    required_missing: list[str]
    preferred_matched: list[str]
    preferred_missing: list[str]
    all_matched_technical: list[str]
    all_missing_technical: list[str]
    soft_skills_in_jd: list[str]
    soft_skills_matched: list[str]
    soft_skills_missing: list[str]
    important_keywords: list[str]
    matched_keywords: list[str]
    missing_keywords: list[str]
    keyword_coverage_percentage: int


def normalize_text(text: str) -> str:
    """Normalize unicode dashes/whitespace for consistent matching."""
    cleaned = (
        text.replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u2212", "-")
        .replace("\u00a0", " ")
    )
    return re.sub(r"[ \t]+", " ", cleaned).strip()


def _compile_alias_pattern(alias: str, *, case_sensitive: bool = False) -> re.Pattern[str]:
    """Build a token-boundary regex safe for symbols (+, #, ., /) without substring leaks."""
    escaped = re.escape(alias)
    # Disallow preceding '.' so '.js' inside 'Node.js' never matches 'js'
    left_boundary = r"(?<![A-Za-z0-9_.])"
    # If alias ends in punctuation like 'c++' or 'c#', disallow trailing alpha/symbol extensions
    if alias[-1].isalnum():
        right_boundary = r"(?![A-Za-z0-9_+#])"
    else:
        right_boundary = r"(?![A-Za-z_+#])"

    extra_guard = ""
    if alias == "Go":
        # Avoid matching sentence-initial English imperative "Go to ..."
        extra_guard = r"(?!\s+(?:to|for|with|through|on|in|back|ahead)\b)"

    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(f"{left_boundary}{escaped}{extra_guard}{right_boundary}", flags)


_COMPILED_TECH_PATTERNS: tuple[tuple[str, tuple[re.Pattern[str], ...]], ...] = tuple(
    (
        skill.canonical_name,
        tuple(
            [_compile_alias_pattern(a, case_sensitive=False) for a in skill.aliases]
            + [
                _compile_alias_pattern(a, case_sensitive=True)
                for a in skill.case_sensitive_aliases
            ]
        ),
    )
    for skill in TECHNICAL_SKILL_DEFINITIONS
)

_COMPILED_SOFT_PATTERNS: tuple[tuple[str, tuple[re.Pattern[str], ...]], ...] = tuple(
    (
        canonical,
        tuple(_compile_alias_pattern(a, case_sensitive=False) for a in aliases),
    )
    for canonical, aliases in SOFT_SKILL_DEFINITIONS.items()
)


def _find_matching_skills(
    text: str,
    compiled_defs: Iterable[tuple[str, tuple[re.Pattern[str], ...]]],
) -> list[str]:
    """Return canonical skill names found in text, ordered by first appearance."""
    normalized = normalize_text(text)
    if not normalized:
        return []

    found_with_pos: list[tuple[int, str]] = []
    for canonical_name, patterns in compiled_defs:
        earliest_pos: int | None = None
        for pattern in patterns:
            match = pattern.search(normalized)
            if match is not None:
                if earliest_pos is None or match.start() < earliest_pos:
                    earliest_pos = match.start()
        if earliest_pos is not None:
            found_with_pos.append((earliest_pos, canonical_name))

    found_with_pos.sort(key=lambda item: item[0])
    return [name for _, name in found_with_pos]


def split_job_description_sections(job_description: str) -> tuple[str, str]:
    """Split a job description deterministically into required and preferred text."""
    normalized = normalize_text(job_description)
    required_chunks: list[str] = []
    preferred_chunks: list[str] = []
    mode = "required"

    for raw_line in normalized.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        # Split inline markers such as "... Docker. Preferred: TypeScript and AWS."
        parts = [part.strip() for part in _INLINE_SECTION_SPLIT_RE.split(line) if part.strip()]
        for part in parts:
            if _PREFERRED_HEADER_RE.match(part):
                mode = "preferred"
                preferred_chunks.append(part)
            elif _REQUIRED_HEADER_RE.match(part):
                mode = "required"
                required_chunks.append(part)
            elif mode == "required" and _PREFERRED_SENTENCE_HINT_RE.search(part):
                preferred_chunks.append(part)
            elif mode == "preferred":
                preferred_chunks.append(part)
            else:
                required_chunks.append(part)

    return "\n".join(required_chunks), "\n".join(preferred_chunks)


def extract_technical_skills(text: str) -> list[str]:
    """Extract canonical technical skills from arbitrary text."""
    return _find_matching_skills(text, _COMPILED_TECH_PATTERNS)


def extract_soft_skills(text: str) -> list[str]:
    """Extract canonical soft skills from arbitrary text."""
    return _find_matching_skills(text, _COMPILED_SOFT_PATTERNS)


def match_resume_to_job_description(
    resume_text: str,
    job_description: str,
) -> DeterministicSkillMatch:
    """Extract required/preferred skills from JD and match against resume text deterministically."""
    required_text, preferred_text = split_job_description_sections(job_description)

    required_skills = extract_technical_skills(required_text)
    required_set = set(required_skills)
    preferred_skills = [
        skill for skill in extract_technical_skills(preferred_text) if skill not in required_set
    ]

    resume_technical = set(extract_technical_skills(resume_text))

    required_matched = [s for s in required_skills if s in resume_technical]
    required_missing = [s for s in required_skills if s not in resume_technical]
    preferred_matched = [s for s in preferred_skills if s in resume_technical]
    preferred_missing = [s for s in preferred_skills if s not in resume_technical]

    all_matched_technical = required_matched + preferred_matched
    all_missing_technical = required_missing + preferred_missing

    # Track soft skills separately so they never distort technical compatibility scoring
    soft_in_jd = extract_soft_skills(job_description)
    resume_soft = set(extract_soft_skills(resume_text))
    soft_matched = [s for s in soft_in_jd if s in resume_soft]
    soft_missing = [s for s in soft_in_jd if s not in resume_soft]

    important_keywords = required_skills + preferred_skills
    matched_keywords = list(all_matched_technical)
    missing_keywords = list(all_missing_technical)
    keyword_coverage = (
        round((len(matched_keywords) / len(important_keywords)) * 100)
        if important_keywords
        else 0
    )

    return DeterministicSkillMatch(
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        required_matched=required_matched,
        required_missing=required_missing,
        preferred_matched=preferred_matched,
        preferred_missing=preferred_missing,
        all_matched_technical=all_matched_technical,
        all_missing_technical=all_missing_technical,
        soft_skills_in_jd=soft_in_jd,
        soft_skills_matched=soft_matched,
        soft_skills_missing=soft_missing,
        important_keywords=important_keywords,
        matched_keywords=matched_keywords,
        missing_keywords=missing_keywords,
        keyword_coverage_percentage=max(0, min(100, keyword_coverage)),
    )
