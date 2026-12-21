from io import BytesIO
from unittest.mock import patch

import pandas as pd

from services.benchmark import build_benchmark_dataset
from services.matching_service import run_matching
from ui.insights import compare, safe_frame, workbook


def test_scenario_and_report():
    interns, depts = build_benchmark_dataset(10)
    before = run_matching(interns, depts)
    capacities = [d.capacity for d in depts]
    results = compare(interns, depts, depts[0].department_id, 0)
    assert len(results) == 2
    assert [d.capacity for d in depts] == capacities
    assert run_matching(interns, depts).result.matches == before.result.matches
    with pd.ExcelFile(BytesIO(workbook(before, interns, depts))) as book:
        assert book.sheet_names == ["תוצאות", "מדדים"]
        assert len(book.parse("תוצאות")) == 10
        assert book.parse("מדדים").iloc[0]["זוגות חוסמים"] == 0
    assert safe_frame(pd.DataFrame({"name": ["=1+1"]})).iat[0, 0] == "'=1+1"


def test_local_repository_and_isolation():
    from services import db
    from services.demo import Demo, seed
    from services.personal import rows

    first = Demo()
    seed(first)
    second = Demo()
    seed(second)
    with patch("services.db.get_connection", return_value=first):
        interns = db.fetch_interns()
        depts = db.fetch_departments()
        db.save_intern(interns[0])
        db.save_department(depts[0])
        b = run_matching(interns, depts)
        assert b.metrics["match_rate"] == 80
        assert compare(interns, depts, "D1", 2)[1]["שיעור שיבוץ (%)"] == 100
        run = db.save_matching_run(b)
        assert len(db.fetch_run_assignments(run)) == 4
        db.delete_intern("I1")
        assert len(db.fetch_interns()) == 4
        db.save_bulk_data(interns, depts)
        assert len(db.fetch_departments()) == 3
        db.clear_database()
        assert db.fetch_interns() == []
        assert len(rows(second.cursor(), "SELECT * FROM interns")) == 5
        assert len(rows(first.cursor(), "SELECT * FROM mm_users")) == 9


def test_offline_no_fallback():
    from streamlit.testing.v1 import AppTest

    with patch("ui.router.initialize", side_effect=OSError("offline")):
        a = AppTest.from_file("app.py", default_timeout=15)
        a.secrets["tidb"] = {"host": "unused"}
        a.run()
        assert not a.exception and "_demo" not in a.session_state
        assert a.error and not a.text_input
        assert any(b.label == "ניסיון חוזר" for b in a.button)
