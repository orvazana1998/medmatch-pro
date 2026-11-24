from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Tuple

from algorithm.eligibility import check_eligibility
from algorithm.scoring import calculate_compatibility_score
from models.entities import Department, Intern


def build_rankings(
    interns: List[Intern],
    departments: List[Department],
) -> Tuple[Dict[str, List[str]], Dict[str, Dict[str, int]], Dict[tuple[str, str], float], Dict[tuple[str, str], list[str]]]:
    """Build system-generated candidate rankings and hospital rankings.

    Candidate rankings are NOT self-declared preferences. They are generated from
    professional compatibility scores among departments for which the intern is eligible.
    """
    scores: Dict[tuple[str, str], float] = {}
    rejection_reasons: Dict[tuple[str, str], list[str]] = {}
    candidate_rankings: Dict[str, List[str]] = defaultdict(list)
    department_candidates: Dict[str, List[tuple[str, float, float, float, str]]] = defaultdict(list)

    for intern in interns:
        eligible_depts: List[tuple[str, float]] = []
        for dept in departments:
            elig = check_eligibility(intern, dept)
            if not elig.eligible:
                rejection_reasons[(intern.intern_id, dept.department_id)] = elig.reasons
                continue
            score = calculate_compatibility_score(intern, dept).total
            scores[(intern.intern_id, dept.department_id)] = score
            eligible_depts.append((dept.department_id, score))
            department_candidates[dept.department_id].append(
                (intern.intern_id, score, intern.interview_score, intern.gpa, intern.intern_id)
            )

        eligible_depts.sort(key=lambda x: (-x[1], x[0]))
        candidate_rankings[intern.intern_id] = [d for d, _ in eligible_depts]

    department_rankings: Dict[str, Dict[str, int]] = {}
    for dept in departments:
        candidates = department_candidates.get(dept.department_id, [])
        # deterministic tie break: compatibility, interview, GPA, then ID
        candidates.sort(key=lambda x: (-x[1], -x[2], -x[3], x[4]))
        department_rankings[dept.department_id] = {
            intern_id: rank for rank, (intern_id, *_rest) in enumerate(candidates, start=1)
        }

    return dict(candidate_rankings), department_rankings, scores, rejection_reasons
