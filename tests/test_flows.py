import pytest
from streamlit.testing.v1 import AppTest

from services.accounts import create, manage
from services.db import _parse_json_field
from services.demo import ADMIN, PASSWORD, Demo, seed
from services.personal import authenticate, rows


def check(app):
    assert not app.exception, app.exception[0].message
    assert not app.error, app.error[0].value


def click(app, text):
    next(b for b in app.button if text in b.label).click().run()
    check(app)


@pytest.fixture
def database(monkeypatch):
    db = Demo()
    seed(db)
    monkeypatch.setattr("services.db.get_connection", lambda: db)
    monkeypatch.setattr("ui.router.get_connection", lambda: db)
    monkeypatch.setattr("ui.router.initialize", lambda: True)
    yield db
    db.dispose()


def enter(app, label, kind):
    email = {
        "מנהל": ADMIN,
        "בית חולים": "hadassah@example.org",
        "מועמד": "candidate1@example.org",
    }[label]
    app.text_input(key="login_email").set_value(email)
    app.text_input(key="login_password").set_value(
        "12345678" if kind == "admin" else PASSWORD
    )
    click(app, "כניסה למערכת")
    assert app.session_state["active_kind"] == kind


def test_roles_and_matching(database):
    a = AppTest.from_file("app.py", default_timeout=15)
    a.run()
    enter(a, "בית חולים", "hospital")
    click(a, "בצע שיבוץ")
    assert a.session_state["matching_bundle"].metrics["matched_candidates"] == 4
    click(a, "השוואת תרחישים")
    click(a, "התנתקות")
    enter(a, "מועמד", "candidate")
    assert any("הדסה" in m.value for m in a.success)
    a.radio[0].set_value("פרופיל").run()
    check(a)
    click(a, "שמירת פרופיל")
    click(a, "התנתקות")
    enter(a, "מנהל", "admin")
    for page in ["משתמשים", "מדדים ומשוב", "שיבוץ קבוצתי"]:
        a.radio[0].set_value(page).run()
        check(a)


def test_seed_permissions_lock():
    db = Demo()
    seed(db)
    c = db.cursor()
    initial = rows(c, "SELECT id,digest FROM mm_users ORDER BY id")
    seed(db)
    assert len(initial) == 9 and initial == rows(
        c, "SELECT id,digest FROM mm_users ORDER BY id"
    )
    assert all(r["digest"].startswith("$argon2id$") for r in initial)
    assert authenticate(c, ADMIN, "12345678", False, False)
    email = "candidate1@example.org"
    uid = rows(c, "SELECT id FROM mm_users WHERE email=%s", (email,))[0]["id"]
    with pytest.raises(PermissionError):
        manage(c, uid, 1, "candidate", True, False, "")
    with pytest.raises(PermissionError):
        create(c, "x@example.org", PASSWORD + "1", "admin", False)
    for _ in range(5):
        assert not authenticate(c, email, "invalid", False, False)
    assert not authenticate(c, email, PASSWORD, False, False)
    manage(c, 1, uid, "candidate", True, False, "")
    assert authenticate(c, email, PASSWORD, False, False)
    assert not create(c, "staff@example.org", PASSWORD + "1", "hospital", False)
    assert not authenticate(c, "staff@example.org", PASSWORD + "1", False, False)
    assert _parse_json_field("bad", []) == []


def test_signup_and_login_errors(database):
    a = AppTest.from_file("app.py", default_timeout=15)
    a.run()
    email = "student@example.org"
    next(i for i in a.text_input if i.label == "דוא״ל להרשמה").set_value(email)
    next(i for i in a.text_input if i.label == "סיסמה חדשה").set_value("example-pass42")
    click(a, "יצירת חשבון")
    assert (
        database.cursor()
        .execute("SELECT real_account FROM mm_users WHERE email=%s", (email,))
        .fetchone()["real_account"]
        == 1
    )
    a.text_input(key="login_email").set_value(email)
    a.text_input(key="login_password").set_value("incorrect")
    next(b for b in a.button if b.label == "כניסה למערכת").click().run()
    assert a.error and a.text_input(key="login_email").value == email
    a.text_input(key="login_password").set_value("example-pass42")
    click(a, "כניסה למערכת")
    assert a.session_state["active_kind"] == "candidate"
    assert a.radio[0].value == "פרופיל"
