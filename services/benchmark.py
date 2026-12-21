from __future__ import annotations

import math

import pandas as pd

from models.entities import Department, Intern
from services.matching_service import run_matching


def build_benchmark_dataset(
    candidate_count: int,
) -> tuple[list[Intern], list[Department]]:
    """Create deterministic synthetic data for controlled runtime benchmarking."""
    equal_weights = {
        "gpa": 0.2,
        "experience": 0.2,
        "certifications": 0.2,
        "skills": 0.2,
        "interview": 0.2,
    }

    capacity_per_department = max(1, math.ceil(candidate_count / 12))

    department_specs = [
        (
            "B01",
            "BH1",
            "הדסה עין כרם",
            "קרדיולוגיה",
            "קרדיולוגיה",
            78.0,
            0.5,
            ["BLS", "ACLS"],
            [],
        ),
        (
            "B02",
            "BH1",
            "הדסה עין כרם",
            "רפואה פנימית",
            "רפואה פנימית",
            75.0,
            0.0,
            ["BLS"],
            [],
        ),
        (
            "B03",
            "BH2",
            "איכילוב",
            "קרדיולוגיה",
            "קרדיולוגיה",
            80.0,
            1.0,
            ["BLS", "ACLS"],
            [],
        ),
        (
            "B04",
            "BH2",
            "איכילוב",
            "רפואת חירום",
            "רפואת חירום",
            74.0,
            0.5,
            ["ACLS"],
            [],
        ),
        (
            "B05",
            "BH3",
            "שערי צדק",
            "רפואת ילדים",
            "רפואת ילדים",
            78.0,
            0.5,
            ["PALS"],
            [],
        ),
        (
            "B06",
            "BH3",
            "שערי צדק",
            "רפואה פנימית",
            "רפואה פנימית",
            77.0,
            0.5,
            ["BLS"],
            [],
        ),
        ("B07", "BH4", "רמב״ם", "רפואת ילדים", "רפואת ילדים", 80.0, 1.0, ["PALS"], []),
        ("B08", "BH4", "רמב״ם", "נוירולוגיה", "נוירולוגיה", 78.0, 0.5, ["BLS"], []),
        ("B09", "BH5", "סורוקה", "רפואת חירום", "רפואת חירום", 72.0, 0.0, ["ACLS"], []),
        ("B10", "BH5", "סורוקה", "אורתופדיה", "אורתופדיה", 76.0, 0.5, ["BLS"], []),
        ("B11", "BH6", "בילינסון", "נוירולוגיה", "נוירולוגיה", 80.0, 1.0, ["BLS"], []),
        ("B12", "BH6", "בילינסון", "אורתופדיה", "אורתופדיה", 78.0, 1.0, ["BLS"], []),
    ]

    regions_by_hospital = {
        "BH1": "ירושלים",
        "BH2": "תל אביב",
        "BH3": "ירושלים",
        "BH4": "חיפה",
        "BH5": "דרום",
        "BH6": "מרכז",
    }

    departments = [
        Department(
            department_id=dept_id,
            hospital_id=hospital_id,
            hospital_name=hospital_name,
            department_name=department_name,
            required_specialty=specialty,
            capacity=capacity_per_department,
            minimum_gpa=min_gpa,
            minimum_experience=min_exp,
            required_certifications=req_certs,
            required_skills=req_skills,
            region=regions_by_hospital[hospital_id],
            weights=equal_weights,
        )
        for (
            dept_id,
            hospital_id,
            hospital_name,
            department_name,
            specialty,
            min_gpa,
            min_exp,
            req_certs,
            req_skills,
        ) in department_specs
    ]

    specialties = [
        "קרדיולוגיה",
        "רפואה פנימית",
        "רפואת ילדים",
        "רפואת חירום",
        "נוירולוגיה",
        "אורתופדיה",
    ]
    profiles = {
        "קרדיולוגיה": (["BLS", "ACLS"], ["אולטרסאונד", "מחקר קליני"]),
        "רפואה פנימית": (["BLS"], ["מחקר קליני", "ניהול צוות"]),
        "רפואת ילדים": (["PALS", "BLS"], ["הוראה קלינית", "ניהול צוות"]),
        "רפואת חירום": (["ACLS", "BLS"], ["טיפול נמרץ", "ניהול צוות"]),
        "נוירולוגיה": (["BLS"], ["מחקר קליני", "אנגלית רפואית"]),
        "אורתופדיה": (["BLS", "ATLS"], ["ניתוח זעיר פולשני", "ניהול צוות"]),
    }
    regions = ["ירושלים", "תל אביב", "מרכז", "חיפה", "דרום", "צפון"]

    interns = []
    for idx in range(1, candidate_count + 1):
        specialty = specialties[(idx - 1) % len(specialties)]
        certifications, skills = profiles[specialty]

        gpa = float(76 + ((idx * 7) % 20))
        experience = float(0.5 + ((idx * 3) % 8) * 0.5)
        interview = float(68 + ((idx * 11) % 29))
        region = regions[(idx - 1) % len(regions)]

        interns.append(
            Intern(
                f"BI{idx:04d}",
                f"בדיקת ביצועים Candidate {idx:04d}",
                specialty,
                gpa,
                experience,
                list(certifications),
                list(skills),
                region,
                interview,
            )
        )

    return interns, departments


def run_full_benchmark() -> pd.DataFrame:
    """Run 5 repetitions for each required input size and summarize runtime."""
    sizes = [10, 50, 100, 250, 500, 1000]
    repetitions = 5
    rows = []

    for size in sizes:
        runtimes = []
        proposals = []
        matched = []

        benchmark_interns, benchmark_departments = build_benchmark_dataset(size)

        for _ in range(repetitions):
            bundle = run_matching(benchmark_interns, benchmark_departments)
            runtimes.append(float(bundle.metrics["runtime_seconds"]))
            proposals.append(int(bundle.metrics["proposals"]))
            matched.append(int(bundle.metrics["matched_candidates"]))

        rows.append(
            {
                "מספר מועמדים": size,
                "הרצות": repetitions,
                "זמן ממוצע בשניות": sum(runtimes) / len(runtimes),
                "זמן מזערי בשניות": min(runtimes),
                "זמן מרבי בשניות": max(runtimes),
                "ממוצע הצעות": sum(proposals) / len(proposals),
                "ממוצע משובצים": sum(matched) / len(matched),
            }
        )

    return pd.DataFrame(rows)
