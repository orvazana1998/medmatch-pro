from algorithm.eligibility import check_eligibility
from algorithm.gale_shapley import gale_shapley_many_to_one
from algorithm.ranking import build_rankings
from algorithm.stability import find_blocking_pairs
from models.entities import Department, Intern


def sample():
    interns = [
        Intern(
            "I1", "A", "Cardiology", 92, 2, ["BLS", "ACLS"], ["ECG"], "Jerusalem", 90
        ),
        Intern(
            "I2", "B", "Cardiology", 86, 1, ["BLS", "ACLS"], ["ECG"], "Jerusalem", 85
        ),
        Intern(
            "I3", "C", "Cardiology", 84, 1, ["BLS", "ACLS"], ["ECG"], "Tel Aviv", 80
        ),
    ]
    depts = [
        Department(
            "D1",
            "H1",
            "Hadassah",
            "Cardiology",
            "Cardiology",
            2,
            80,
            1,
            ["BLS", "ACLS"],
            ["ECG"],
        ),
        Department(
            "D2",
            "H2",
            "Ichilov",
            "Cardiology",
            "Cardiology",
            1,
            80,
            1,
            ["BLS", "ACLS"],
            ["ECG"],
        ),
    ]
    return interns, depts


def test_eligibility_passes():
    interns, depts = sample()
    assert check_eligibility(interns[0], depts[0]).eligible


def test_many_to_one_is_stable_and_respects_capacity():
    interns, depts = sample()
    candidate_rankings, department_rankings, scores, _ = build_rankings(interns, depts)
    capacities = {d.department_id: d.capacity for d in depts}
    result = gale_shapley_many_to_one(
        candidate_rankings, department_rankings, capacities
    )

    assert all(
        len(result.department_assignments[d]) <= capacities[d] for d in capacities
    )
    assigned = [i for group in result.department_assignments.values() for i in group]
    assert len(assigned) == len(set(assigned))
    assert set(assigned) == set(result.matches)
    assert (
        find_blocking_pairs(
            result.matches, candidate_rankings, department_rankings, capacities
        )
        == []
    )
    assert all((c, d) in scores for c, d in result.matches.items())


def test_reference_output():
    from services.matching_service import run_matching

    b = run_matching(*sample())
    assert b.result.department_assignments == {"D1": ["I1", "I2"], "D2": ["I3"]}
    assert b.result.matches == {"I1": "D1", "I2": "D1", "I3": "D2"}
    assert b.result.unmatched_candidates == []
    assert b.result.unfilled_positions == {"D1": 0, "D2": 0}
    assert b.result.number_of_proposals == b.result.iterations == 4
    assert b.scores == {
        (i, d): s
        for i, s in zip(["I1", "I2", "I3"], [91.6, 88.2, 86.8])
        for d in ["D1", "D2"]
    }
    assert b.candidate_rankings == {i: ["D1", "D2"] for i in b.result.matches}
    assert b.department_rankings == {
        d: {"I1": 1, "I2": 2, "I3": 3} for d in ["D1", "D2"]
    }
    assert not b.blocking_pairs and not b.rejection_reasons


def test_ties_zero_empty_and_blocking():
    from dataclasses import replace

    candidates, depts = sample()
    a = candidates[0]
    prefs, ranks, *_ = build_rankings([replace(a, intern_id="Z"), a], depts[::-1])
    assert prefs["Z"] == ["D1", "D2"] and ranks["D1"] == {"I1": 1, "Z": 2}
    assert gale_shapley_many_to_one({}, {}, {}).matches == {}
    cap = {"D1": 0, "D2": 1}
    r = gale_shapley_many_to_one(prefs, ranks, cap)
    assert r.matches == {"I1": "D2"} and r.unmatched_candidates == ["Z"]
    assert find_blocking_pairs({"Z": "D2"}, prefs, ranks, cap) == [("I1", "D2")]


def test_input_and_score():
    from dataclasses import replace

    from algorithm.scoring import calculate_compatibility_score
    from utils.validation import validate_department, validate_intern

    candidates, depts = sample()
    a, d = candidates[0], depts[0]
    assert validate_intern(replace(a, gpa=101))
    assert validate_department(replace(d, capacity=-1))
    assert not check_eligibility(replace(a, skills=[]), d).eligible
    assert calculate_compatibility_score(a, d).components == dict(
        gpa=92, experience=76, certifications=100, skills=100, interview=90
    )
