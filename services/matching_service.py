from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from algorithm.gale_shapley import MatchingResult, gale_shapley_many_to_one
from algorithm.metrics import calculate_metrics
from algorithm.ranking import build_rankings
from algorithm.stability import find_blocking_pairs
from models.entities import Department, Intern


@dataclass(frozen=True)
class MatchingBundle:
    result: MatchingResult
    candidate_rankings: Dict[str, List[str]]
    department_rankings: Dict[str, Dict[str, int]]
    scores: Dict[tuple[str, str], float]
    rejection_reasons: Dict[tuple[str, str], list[str]]
    blocking_pairs: list[tuple[str, str]]
    metrics: Dict[str, float]


def run_matching(interns: List[Intern], departments: List[Department]) -> MatchingBundle:
    candidate_rankings, department_rankings, scores, rejection_reasons = build_rankings(interns, departments)
    capacities = {d.department_id: d.capacity for d in departments}
    result = gale_shapley_many_to_one(candidate_rankings, department_rankings, capacities)
    blocking_pairs = find_blocking_pairs(
        result.matches, candidate_rankings, department_rankings, capacities
    )
    eligible_candidates_count = sum(1 for c, prefs in candidate_rankings.items() if prefs)
    metrics = calculate_metrics(
        result,
        [i.intern_id for i in interns],
        capacities,
        scores,
        len(blocking_pairs),
        eligible_candidates_count,
    )
    return MatchingBundle(
        result=result,
        candidate_rankings=candidate_rankings,
        department_rankings=department_rankings,
        scores=scores,
        rejection_reasons=rejection_reasons,
        blocking_pairs=blocking_pairs,
        metrics=metrics,
    )
