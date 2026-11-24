from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from models.entities import Department, Intern


@dataclass(frozen=True)
class ScoreBreakdown:
    total: float
    components: Dict[str, float]


def validate_weights(weights: Dict[str, float]) -> None:
    required = {"gpa", "experience", "certifications", "skills", "interview"}
    if set(weights) != required:
        raise ValueError(f"weights must contain exactly: {sorted(required)}")
    if any(v < 0 for v in weights.values()):
        raise ValueError("weights cannot be negative")
    if abs(sum(weights.values()) - 1.0) > 1e-6:
        raise ValueError("weights must sum to 1.0")


def _ratio_score(actual: float, minimum: float, stretch: float) -> float:
    """Normalize a numeric factor to 0..100, with 100 reached above the threshold."""
    if minimum <= 0:
        return max(0.0, min(100.0, actual / max(stretch, 1.0) * 100.0))
    if actual < minimum:
        return 0.0
    return min(100.0, 70.0 + ((actual - minimum) / max(stretch, 1.0)) * 30.0)


def calculate_compatibility_score(intern: Intern, department: Department) -> ScoreBreakdown:
    """Return an explainable 0..100 professional compatibility score."""
    validate_weights(department.weights)

    gpa_score = max(0.0, min(100.0, intern.gpa))
    experience_score = _ratio_score(
        intern.experience_years,
        department.minimum_experience,
        stretch=5.0,
    )

    req_certs = {c.strip().lower() for c in department.required_certifications if c.strip()}
    intern_certs = {c.strip().lower() for c in intern.certifications if c.strip()}
    if req_certs:
        certification_score = 100.0 * len(req_certs & intern_certs) / len(req_certs)
    else:
        certification_score = 100.0

    req_skills = {s.strip().lower() for s in department.required_skills if s.strip()}
    intern_skills = {s.strip().lower() for s in intern.skills if s.strip()}
    if req_skills:
        skills_score = 100.0 * len(req_skills & intern_skills) / len(req_skills)
    else:
        skills_score = 100.0

    interview_score = max(0.0, min(100.0, intern.interview_score))

    raw = {
        "gpa": gpa_score,
        "experience": experience_score,
        "certifications": certification_score,
        "skills": skills_score,
        "interview": interview_score,
    }
    total = sum(raw[k] * department.weights[k] for k in raw)
    return ScoreBreakdown(total=round(total, 2), components={k: round(v, 2) for k, v in raw.items()})
