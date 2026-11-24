from __future__ import annotations

from typing import Dict, List

from algorithm.gale_shapley import MatchingResult


def calculate_metrics(
    result: MatchingResult,
    candidate_ids: List[str],
    capacities: Dict[str, int],
    scores: Dict[tuple[str, str], float],
    blocking_pairs_count: int,
    eligible_candidates_count: int,
) -> Dict[str, float]:
    total_candidates = len(candidate_ids)
    total_positions = sum(max(0, c) for c in capacities.values())
    matched = len(result.matches)
    filled = sum(len(v) for v in result.department_assignments.values())
    matched_scores = [scores[(c, d)] for c, d in result.matches.items() if (c, d) in scores]

    return {
        "total_candidates": total_candidates,
        "eligible_candidates": eligible_candidates_count,
        "total_positions": total_positions,
        "matched_candidates": matched,
        "unmatched_candidates": total_candidates - matched,
        "filled_positions": filled,
        "unfilled_positions": max(0, total_positions - filled),
        "match_rate": (matched / total_candidates * 100.0) if total_candidates else 0.0,
        "fill_rate": (filled / total_positions * 100.0) if total_positions else 0.0,
        "eligibility_rate": (eligible_candidates_count / total_candidates * 100.0) if total_candidates else 0.0,
        "average_compatibility": sum(matched_scores) / len(matched_scores) if matched_scores else 0.0,
        "blocking_pairs": blocking_pairs_count,
        "runtime_seconds": result.runtime_seconds,
        "proposals": result.number_of_proposals,
        "iterations": result.iterations,
    }
