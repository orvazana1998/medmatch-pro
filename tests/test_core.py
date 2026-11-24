from algorithm.eligibility import check_eligibility
from algorithm.ranking import build_rankings
from algorithm.stability import find_blocking_pairs
from algorithm.gale_shapley import gale_shapley_many_to_one
from models.entities import Department, Intern


def sample():
    interns = [
        Intern("I1", "A", "Cardiology", 92, 2, ["BLS", "ACLS"], ["ECG"], "Jerusalem", 90),
        Intern("I2", "B", "Cardiology", 86, 1, ["BLS", "ACLS"], ["ECG"], "Jerusalem", 85),
        Intern("I3", "C", "Cardiology", 84, 1, ["BLS", "ACLS"], ["ECG"], "Tel Aviv", 80),
    ]
    depts = [
        Department("D1", "H1", "Hadassah", "Cardiology", "Cardiology", 2, 80, 1, ["BLS", "ACLS"], ["ECG"]),
        Department("D2", "H2", "Ichilov", "Cardiology", "Cardiology", 1, 80, 1, ["BLS", "ACLS"], ["ECG"]),
    ]
    return interns, depts


def test_eligibility_passes():
    interns, depts = sample()
    assert check_eligibility(interns[0], depts[0]).eligible


def test_many_to_one_is_stable_and_respects_capacity():
    interns, depts = sample()
    candidate_rankings, department_rankings, scores, _ = build_rankings(interns, depts)
    capacities = {d.department_id: d.capacity for d in depts}
    result = gale_shapley_many_to_one(candidate_rankings, department_rankings, capacities)

    assert all(len(result.department_assignments[d]) <= capacities[d] for d in capacities)
    assert len(result.matches) == len(set(result.matches))
    assert find_blocking_pairs(result.matches, candidate_rankings, department_rankings, capacities) == []
    assert all((c, d) in scores for c, d in result.matches.items())
