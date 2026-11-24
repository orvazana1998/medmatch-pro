from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class Intern:
    intern_id: str
    full_name: str
    specialty: str
    gpa: float
    experience_years: float
    certifications: List[str] = field(default_factory=list)
    skills: List[str] = field(default_factory=list)
    region: str = ""
    interview_score: float = 0.0


@dataclass(frozen=True)
class Department:
    department_id: str
    hospital_id: str
    hospital_name: str
    department_name: str
    required_specialty: str
    capacity: int
    minimum_gpa: float
    minimum_experience: float
    required_certifications: List[str] = field(default_factory=list)
    required_skills: List[str] = field(default_factory=list)
    region: str = ""
    weights: Dict[str, float] = field(default_factory=lambda: {
        "gpa": 0.20,
        "experience": 0.20,
        "certifications": 0.20,
        "skills": 0.20,
        "interview": 0.20,
    })
