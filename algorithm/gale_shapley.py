from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
from typing import Dict, List


@dataclass(frozen=True)
class MatchingResult:
    matches: Dict[str, str]
    department_assignments: Dict[str, List[str]]
    unmatched_candidates: List[str]
    unfilled_positions: Dict[str, int]
    number_of_proposals: int
    iterations: int
    runtime_seconds: float


def gale_shapley_many_to_one(
    candidate_rankings: Dict[str, List[str]],
    department_rankings: Dict[str, Dict[str, int]],
    capacities: Dict[str, int],
) -> MatchingResult:
    """Many-to-one deferred acceptance using system-generated candidate rankings.

    Candidates propose according to professional compatibility ranking. Departments
    hold their highest-ranked candidates up to capacity and reject the rest.
    """
    start = perf_counter()
    next_proposal_index = {candidate: 0 for candidate in candidate_rankings}
    free_candidates = [c for c in candidate_rankings if candidate_rankings[c]]
    held: Dict[str, List[str]] = {d: [] for d in capacities}
    proposals = 0
    iterations = 0

    while free_candidates:
        iterations += 1
        candidate = free_candidates.pop(0)
        prefs = candidate_rankings.get(candidate, [])
        idx = next_proposal_index[candidate]
        if idx >= len(prefs):
            continue

        department = prefs[idx]
        next_proposal_index[candidate] += 1
        proposals += 1

        cap = max(0, int(capacities.get(department, 0)))
        if cap == 0 or candidate not in department_rankings.get(department, {}):
            if next_proposal_index[candidate] < len(prefs):
                free_candidates.append(candidate)
            continue

        held[department].append(candidate)
        rank_map = department_rankings[department]
        held[department].sort(key=lambda c: rank_map.get(c, 10**9))

        if len(held[department]) > cap:
            rejected = held[department].pop()
            if next_proposal_index[rejected] < len(candidate_rankings.get(rejected, [])):
                free_candidates.append(rejected)

    matches: Dict[str, str] = {}
    for department, candidates in held.items():
        for candidate in candidates:
            matches[candidate] = department

    unmatched = [c for c in candidate_rankings if c not in matches]
    unfilled = {
        d: max(0, int(capacities.get(d, 0)) - len(held.get(d, [])))
        for d in capacities
    }

    return MatchingResult(
        matches=matches,
        department_assignments=held,
        unmatched_candidates=unmatched,
        unfilled_positions=unfilled,
        number_of_proposals=proposals,
        iterations=iterations,
        runtime_seconds=perf_counter() - start,
    )
