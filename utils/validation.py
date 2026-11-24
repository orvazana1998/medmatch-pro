from __future__ import annotations

from typing import List

from models.entities import Department, Intern


def validate_intern(intern: Intern) -> List[str]:
    errors: List[str] = []
    if not intern.intern_id.strip():
        errors.append("InternID חובה")
    if not intern.full_name.strip():
        errors.append("שם מלא חובה")
    if not intern.specialty.strip():
        errors.append("תחום התמחות חובה")
    if not 0 <= intern.gpa <= 100:
        errors.append("GPA חייב להיות בין 0 ל-100")
    if intern.experience_years < 0:
        errors.append("שנות ניסיון לא יכולות להיות שליליות")
    if not 0 <= intern.interview_score <= 100:
        errors.append("ציון ראיון חייב להיות בין 0 ל-100")
    return errors


def validate_department(department: Department) -> List[str]:
    errors: List[str] = []
    if not department.department_id.strip():
        errors.append("DepartmentID חובה")
    if not department.hospital_name.strip():
        errors.append("שם בית חולים חובה")
    if not department.department_name.strip():
        errors.append("שם מחלקה חובה")
    if not department.required_specialty.strip():
        errors.append("תחום התמחות נדרש הוא חובה")
    if department.capacity < 0:
        errors.append("Capacity לא יכול להיות שלילי")
    if not 0 <= department.minimum_gpa <= 100:
        errors.append("MinimumGPA חייב להיות בין 0 ל-100")
    if department.minimum_experience < 0:
        errors.append("MinimumExperience לא יכול להיות שלילי")
    if abs(sum(department.weights.values()) - 1.0) > 1e-6:
        errors.append("משקלי ההתאמה חייבים להסתכם ל-100%")
    return errors
