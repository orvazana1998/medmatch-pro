import csv
import json
from datetime import date, timedelta
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest

from services.personal import (
    HASH,
    SCHEMA,
    SEED,
    assess,
    authenticate,
    available,
    migrate,
)


def test_catalog():
    with SEED.open(encoding="utf-8-sig") as f:
        seed = list(csv.DictReader(f))
    assert len({o["id"] for o in seed}) == len(seed) >= 33
    assert (
        len(
            {
                o["source"]
                for o in seed
                if o["type"] == "פרסום" and o["source"].startswith("https://")
            }
        )
        >= 30
    )
    assert [o["id"] for o in seed if o["status"] == "1"] == ["17"]
    c = MagicMock()
    c.fetchall.return_value = [{"name": k} for k in SCHEMA]
    migrate(c)
    inserts = c.execute.call_args_list[1:]
    assert len(inserts) == len(seed)
    for call in inserts:
        sql, args = call.args
        assert "ON DUPLICATE KEY UPDATE id=id" in sql
        assert sql.count("%s") == len(args)


def test_age_and_source():
    today = date.today()
    o = dict(official="https://hospital.example/apply", checked=today, status=1)
    assert available(o, today)
    assert not available(o, today + timedelta(days=15))
    assert not available(dict(o, official="javascript:invalid"), today)
    assert not available(dict(o, status=0), today)


def test_matching():
    p = dict(
        fields=["ילדים"], regions=["צפון"], gpa=90, years=3, certs=["A"], skills=["B"]
    )
    o = dict(id="1", institution="test", field="ילדים", region="צפון", criteria="{}")
    assert assess(p, o)[2] is None
    o["criteria"] = json.dumps(dict(gpa=80, years=2, certs=["A"], skills=["B"]))
    assert 0 < assess(p, o)[2] <= 100
    for change in [dict(gpa=None), dict(years=1), dict(certs=[])]:
        rank, notes, score = assess(dict(p, **change), o)
        assert not rank[0] and score is None and notes


def test_password():
    c = MagicMock()
    pwd = "synthetic-password"
    c.fetchall.return_value = [
        dict(id=7, digest=HASH.hash(pwd), joined="today", last_login=None)
    ]
    assert not authenticate(c, "a@example.org", pwd + "x", False, False)
    assert "locked" in c.execute.call_args.args[0]
    assert authenticate(c, "a@example.org", pwd, False, False)[0] == 7


def test_pages():
    db = MagicMock()
    c = db.cursor.return_value.__enter__.return_value
    saved_profile = [None]
    role = ["candidate"]

    def query(sql, args=()):
        result = []
        if "UPDATE mm_users SET profile" in sql:
            saved_profile[0] = args[0]
        if "FROM mm_positions" in sql:
            result = [
                dict(
                    id="1",
                    institution="test",
                    field="ילדים",
                    region="צפון",
                    status=1,
                    source="https://example.org",
                    official="https://example.org",
                    published=None,
                    visible_since=None,
                    checked=date.today(),
                    source_type="test",
                    criteria="{}",
                )
            ]
        if "CURRENT_DATE" in sql:
            result = [dict(d=date.today())]
        if "SELECT id,email,kind,profile" in sql:
            assert args == (7,)
            result = [
                dict(
                    id=7,
                    email="a@example.org",
                    kind=role[0],
                    profile=saved_profile[0],
                    digest="test",
                )
            ]
        if "FROM mm_tracking WHERE" in sql:
            assert args == (7,)
        c.fetchall.return_value = result

    c.execute.side_effect = query
    with (
        patch("ui.router.initialize", return_value=True),
        patch("ui.router.get_connection", return_value=db),
    ):
        a = AppTest.from_file("app.py")
        a.secrets["tidb"] = {"host": "unused"}
        a.run(timeout=15)
        assert not a.exception and not a.error
        a.session_state["auth_digest"] = "test"
        a.session_state["auth"] = (7, "test", None)
        a.run()
        assert not a.exception and len(a.text_input) >= 3
        a.text_input[0].set_value("test")
        a.multiselect[0].select("ילדים")
        a.button[-1].click().run()
        assert not a.exception and not a.error
        assert any(
            "INSERT INTO mm_events" in call.args[0] for call in c.execute.call_args_list
        )
        a.radio[0].set_value("התאמות").run()
        assert not a.exception and not a.error
        next(b for b in a.button if "בדיקת התאמה" in b.label).click().run()
        assert any(
            "INSERT INTO mm_events" in call.args[0] and call.args[1][2] == "match"
            for call in c.execute.call_args_list
        )
        next(b for b in a.button if "שמירה למעקב" in b.label).click().run()
        assert any(
            "INSERT INTO mm_tracking" in call.args[0] and call.args[1] == (7, "1")
            for call in c.execute.call_args_list
        )
        for page in ["מעקב", "משוב", "התאמות", "היסטוריה"]:
            a.radio[0].set_value(page).run()
            assert not a.exception and not a.error
        del a.session_state["active_kind"]
        role[0] = "admin"
        a.run()
        assert not a.exception and not a.error
