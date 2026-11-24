# MedMatch

Academic MVP for an Operations Research 2 project: a decision-support system for matching medical interns to hospital positions using a many-to-one Gale–Shapley / Deferred Acceptance algorithm.

## Core design

- One web application.
- Two separate user portals: Intern and Hospital.
- Interns provide professional candidate data only; they do not manually rank hospitals.
- Hospitals define departments, capacity, hard requirements and scoring weights.
- The system performs Eligibility -> Compatibility Scoring -> Ranking -> Gale–Shapley -> Stability Verification -> Metrics.

## Run

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests

```bash
pytest -q
```

## Academic note

The candidate-side ranking used by Gale–Shapley is system-generated from professional compatibility, not a self-declared hospital preference. The algorithm is implemented directly in `algorithm/gale_shapley.py` rather than delegated to a stable-matching library.

## Current MVP

Implemented:
- separate Intern and Hospital portals
- manual input and validation
- hard-constraint eligibility
- explainable compatibility score
- deterministic rankings
- many-to-one Gale–Shapley
- blocking-pair stability check
- KPI metrics and result tables
- core pytest coverage

Planned next phases:
- separate Excel templates/imports
- persistence/database
- detailed score explanations in UI
- What-If analysis
- benchmark generator and runtime graph
- FCFS baseline comparison
- exports and richer dashboards
