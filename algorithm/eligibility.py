from __future__ import annotations

from dataclasses import dataclass
from typing import List

from models.entities import Department, Intern


@dataclass(frozen=True)
class EligibilityResult:
    eligible: bool
    reasons: List[str]


def _norm(values: List[str]) -> set[str]:
    return {v.strip().lower() for v in values if str(v).strip()}


def check_eligibility(intern: Intern, department: Department) -> EligibilityResult:
    """Check hard constraints. Hard constraints cause rejection, not a lower score."""
    reasons: List[str] = []

    if intern.specialty.strip().lower() != department.required_specialty.strip().lower():
        reasons.append("תחום ההתמחות אינו תואם לדרישת המחלקה")

    if intern.gpa < department.minimum_gpa:
        reasons.append(f"ממוצע נמוך מהמינימום ({department.minimum_gpa:.1f})")

    if intern.experience_years < department.minimum_experience:
        reasons.append(
            f"ניסיון נמוך מהמינימום ({department.minimum_experience:.1f} שנים)"
        )

    intern_certs = _norm(intern.certifications)
    missing_certs = [
        cert for cert in department.required_certifications
        if cert.strip().lower() not in intern_certs
    ]
    if missing_certs:
        reasons.append("חסרות הסמכות חובה: " + ", ".join(missing_certs))

    intern_skills = _norm(intern.skills)
    missing_skills = [
        skill for skill in department.required_skills
        if skill.strip().lower() not in intern_skills
    ]
    if missing_skills:
        reasons.append("חסרות מיומנויות חובה: " + ", ".join(missing_skills))

    return EligibilityResult(eligible=not reasons, reasons=reasons)
