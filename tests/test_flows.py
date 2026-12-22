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


def test_watchlist(database):
    from services.personal import STEPS

    c = database.cursor()
    a = AppTest.from_file("app.py", default_timeout=15).run()
    enter(a, "מועמד", "candidate")
    click(a, "הפעלת עדכונים אישיים")
    click(a, "פרטים ופתיחת המקור")
    click(a, "שמירת מסלול למעקב")
    pid = rows(c, "SELECT pid FROM mm_tracking")[0]["pid"]
    c.execute("UPDATE mm_positions SET status=3 WHERE id=%s", (pid,))
    database.commit()
    a.radio[0].set_value("מעקב").run()
    check(a)
    assert any("זמינות השתנתה" in m.value for m in a.markdown)
    click(a, "סימון כל העדכונים כנקראו")
    assert not any("זמינות השתנתה" in m.value for m in a.markdown)
    next(s for s in a.selectbox if s.label == "מצב").select(STEPS[1]).run()
    next(b for b in a.button if b.label == "עדכון").click().run()
    check(a)
    assert rows(c, "SELECT step FROM mm_tracking")[0]["step"] == 1
    a.run()
    click(a, "ביטול עדכונים")

    assert not rows(c, "SELECT * FROM mm_alert_settings")
    assert not rows(c, "SELECT * FROM mm_events WHERE action='source'")


def test_real_activity(database):
    from services.activity import event, usage

    c = database.cursor()
    a, b, demo = rows(
        c, "SELECT id FROM mm_users WHERE kind='candidate' ORDER BY id LIMIT 3"
    )
    c.execute(
        "UPDATE mm_users SET real_account=1,joined='2001-01-01' WHERE id IN (%s,%s)",
        (a["id"], b["id"]),
    )
    event(c, b["id"], "other", "login")
    event(c, demo["id"], "test", "save")
    for action in ["register", "view", "source"]:
        event(c, a["id"], "first", action)
    metrics, counts = usage(c)
    assert all(
        metrics[k] == 1
        for k in ("active1", "active7", "active30", "visits", "retained")
    )
    assert counts == {"register": 1, "login": 1, "view": 1, "source": 1}
    assert not rows(c, "SELECT * FROM mm_tracking")


def test_alert_relevance_and_expiry():
    from datetime import date, timedelta
    from services.activity import notifications, snapshot

    today = date.today()
    o = dict(
        id="42",
        field="ילדים",
        region="מרכז",
        institution="מוסד",
        status=1,
        criteria='{"license":true}',
        official="https://example.org/post",
        checked=today,
    )
    p = dict(
        fields=["ילדים"],
        regions=["מרכז"],
        certs=[],
        skills=[],
        gpa=None,
        years=None,
        israeli_license=True,
    )
    now = snapshot([o], today)
    assert notifications({}, now, [o], {}, p) == [(o, "התאמה חדשה")]
    assert not notifications(now, now, [o], {}, p)
    assert not notifications({}, now, [o], {}, dict(p, regions=["צפון"]))
    assert not notifications({}, now, [o], {}, dict(p, israeli_license=False))
    expired = snapshot([o], today + timedelta(days=15))
    assert notifications(now, expired, [o], {"42": {}}, p) == [
        (o, "זמינות השתנתה · ממתין לאימות")
    ]
