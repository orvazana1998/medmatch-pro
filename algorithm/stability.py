from __future__ import annotations

from typing import Dict, List, Tuple


def find_blocking_pairs(
    matches: Dict[str, str],
    candidate_rankings: Dict[str, List[str]],
    department_rankings: Dict[str, Dict[str, int]],
    capacities: Dict[str, int],
) -> List[Tuple[str, str]]:
    """Return all blocking pairs under the ranking model used by the matcher."""
    assigned_by_department: Dict[str, List[str]] = {d: [] for d in capacities}
    for candidate, dept in matches.items():
        assigned_by_department.setdefault(dept, []).append(candidate)

    blocking: List[Tuple[str, str]] = []

    for candidate, ranking in candidate_rankings.items():
        current = matches.get(candidate)
        if current in ranking:
            better_departments = ranking[: ranking.index(current)]
        else:
            better_departments = ranking

        for dept in better_departments:
            rank_map = department_rankings.get(dept, {})
            if candidate not in rank_map:
                continue

            assigned = assigned_by_department.get(dept, [])
            capacity = max(0, capacities.get(dept, 0))
            if len(assigned) < capacity:
                blocking.append((candidate, dept))
                continue

            if assigned:
                worst_assigned_rank = max(rank_map.get(c, 10**9) for c in assigned)
                if rank_map[candidate] < worst_assigned_rank:
                    blocking.append((candidate, dept))

    return blocking
