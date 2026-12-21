import json
import secrets
from datetime import date, timedelta

import streamlit as st
import pandas as pd
import pymysql

from services.db import get_connection
from services.personal import (authenticate, assess, available, migrate, rows, split,
                               valid_url, STATES, STEPS)

S = st.session_state


@st.cache_resource
def initialize():
    with get_connection() as db, db.cursor() as c:
        migrate(c)
        db.commit()
    return True


def logout():
    S.clear()
    st.rerun()


def commit(db):
    db.commit()
    st.rerun()


def search(items):
    a, b, d = st.columns(3)
    for col, label, key in [(a, "תחום", "field"), (b, "מוסד או עיר", "institution"), (d, "אזור", "region")]:
        choice = col.selectbox(label, ["הכול"] + sorted({x[key] for x in items}))
        if choice != "הכול":
            items = [x for x in items if x[key] == choice]
    return items


def title(o):
    return f"{o['field']}  ·  {o['institution']}"


def listing(o):
    st.subheader(title(o))
    st.caption(f"{o['region']}  •  פורסם {o['published'] or 'במועד לא ידוע'}  •  אומת {o['checked']}")
    if json.loads(o["criteria"]).get("license"):
        st.caption("דרישה שפורסמה • רישיון ישראלי לעסוק ברפואה")
    st.link_button("לפרטים ולהגשה במקור הרשמי ↗", o["official"])


def home(db, c, items):
    st.header("הדרך להתמחות שלך")
    st.write("גלו אילו מחלקות מתאימות לפרופיל שלכם ועקבו אחרי מועמדויות. למוסדות משתתפים מוצע שיבוץ יציב לפי העדפות וקיבולת.")
    mode = st.radio("גישה למערכת", ["כניסה למועמדים", "הרשמה", "בתי חולים", "מנהל מערכת"], horizontal=True)
    with st.form("login", clear_on_submit=True):
        a, b = st.columns(2)
        email = a.text_input("דוא״ל", max_chars=254)
        password = b.text_input("סיסמה • 12 עד 128 תווים", type="password", max_chars=128)
        if st.form_submit_button(mode, type="primary"):
            session = authenticate(c, email, password, mode == "הרשמה", st.secrets.get("production", False))
            db.commit()
            if session:
                role = rows(c, "SELECT kind FROM mm_users WHERE id=%s", (session[0],))[0]["kind"]
                if role == {"בתי חולים":"hospital", "מנהל מערכת":"admin"}.get(mode, "candidate"):
                    S.auth = session
                    st.rerun()
            st.error("לא ניתן להמשיך. בדקו את פרטי הכניסה, סוג החשבון ואורך הסיסמה.")
    st.subheader("פורסמו לאחרונה • תקנים מאומתים")
    filtered = search(items)
    if not filtered:
        st.info("אין כרגע פרסומים מאומתים להצגה בבחירה זו.")
    for o in filtered:
        with st.container(border=True):
            listing(o)


def profile(p, fields, regions):
    def multi(label, options, key):
        values = p.get(key, [])
        return st.multiselect(label, sorted(set(options) | set(values)), default=values)

    stages = ["סטודנט לרפואה", "סטאז׳ר", "רופא בעל רישיון"]
    with st.form("professional"):
        a, b = st.columns(2)
        with a:
            name = st.text_input("שם מלא", p.get("name",""))
            phone = st.text_input("טלפון", p.get("phone",""))
            stage = st.selectbox("שלב מקצועי", stages, index=stages.index(p.get("stage", stages[0])))
            licensed = st.checkbox("ברשותי רישיון ישראלי לעסוק ברפואה",p.get("israeli_license",False))
            school = st.text_input("מוסד לימודים", p.get("school",""))
            interests = multi("תחומים מבוקשים", fields, "fields")
            areas = multi("אזורים מועדפים", regions, "regions")
        with b:
            gpa = st.number_input("ממוצע (רשות)", 0., 100., value=p.get("gpa"))
            years = st.number_input("שנות ניסיון", 0., 80., value=p.get("years"))
            certs = split(st.text_input("הסמכות בפסיקים", ", ".join(p.get("certs",[]))))
            skills = split(st.text_input("מיומנויות בפסיקים", ", ".join(p.get("skills",[]))))
            start = st.date_input("זמינות", value=p.get("start") and date.fromisoformat(p["start"]))
        if st.form_submit_button("שמירת פרופיל", type="primary"):
            if name.strip() and interests:
                return dict(name=name, phone=phone, stage=stage, israeli_license=licensed, school=school, fields=interests,
                            regions=areas, gpa=gpa, years=years, certs=certs, skills=skills,
                            start=start.isoformat() if start else None)
            st.warning("יש למלא שם ולבחור תחום אחד לפחות.")


def candidate(db, c, user, catalog, items, today):
    uid, sid, last = S.auth
    def record(action, payload=None):
        c.execute("INSERT INTO mm_events VALUES (%s,%s,NOW(),%s,%s)",
                  (uid, sid, action, json.dumps(payload, ensure_ascii=False)))
        commit(db)

    p = json.loads(user["profile"] or "{}")
    tracking = {r["pid"]:r for r in rows(c,"SELECT * FROM mm_tracking WHERE uid=%s",(uid,))}
    st.header("האזור האישי")
    st.caption("ההמלצות הן הערכה בלבד. קבלה ושיבוץ רשמי מחייבים השתתפות של המוסד.")
    page = st.radio("ניווט", ["התאמות", "מעקב", "פרופיל", "היסטוריה", "משוב"], horizontal=True,
                    index=0 if p else 2)
    if page == "פרופיל":
        st.text(user["email"])
        updated = profile(p, [o["field"].split(" – ")[0] for o in catalog]+["פנימית","כירורגיה"],
                          [o["region"] for o in catalog])
        if updated:
            c.execute("UPDATE mm_users SET profile=%s WHERE id=%s", (json.dumps(updated,ensure_ascii=False), uid))
            record("profile")
    elif page == "היסטוריה":
        for r in rows(c,"SELECT happened,details FROM mm_events WHERE uid=%s AND action='match' ORDER BY happened DESC",(uid,)):
            with st.expander(str(r["happened"])):
                st.dataframe(pd.DataFrame(json.loads(r["details"])), hide_index=True)
    elif page == "משוב":
        with st.form("feedback"):
            scores = [st.radio(q, range(1,6), horizontal=True,index=None) for q in
                      ["עד כמה ההמלצות רלוונטיות?", "עד כמה עזרנו בחיפוש?", "האם המידע ברור?", "האם תחזרו להשתמש במערכת?"]]
            wishes = st.text_area("אילו יכולות נוספות תרצו לראות?",max_chars=2000)
            if st.form_submit_button("שליחת משוב"):
                if None in scores:
                    st.warning("יש לדרג את ארבע השאלות מ־1 עד 5")
                else:
                    c.execute("REPLACE INTO mm_feedback VALUES (%s,%s,%s,%s,%s,%s)", (uid,*scores,wishes))
                    S.thanks = True
                    record("feedback")
        if S.pop("thanks",False):
            st.success("תודה על המשוב!")
    elif page == "מעקב":
        st.caption("עדכון ידני בלבד. שינוי סטטוס כאן אינו שולח מועמדות למוסד.")
        if not tracking:
            st.info("הזדמנויות שתשמרו יופיעו כאן.")
        for o in catalog:
            pid = o["id"]
            if pid not in tracking:
                continue
            t = tracking[pid]
            with st.container(border=True):
                if o in items:
                    listing(o)
                else:
                    st.write(title(o))
                    st.warning("אין אימות עדכני לזמינות התקן")
                with st.form("track"+pid):
                    step = st.selectbox("מצב", STEPS,index=t["step"])
                    task = st.text_input("משימה או הכנה לראיון",t["task"] or "")
                    due = st.date_input("תזכורת להגשה או לראיון", value=t["reminder"])
                    if st.form_submit_button("עדכון"):
                        c.execute("UPDATE mm_tracking SET step=%s,task=%s,reminder=%s WHERE uid=%s AND pid=%s",
                                  (STEPS.index(step),task,due,uid,pid))
                        record("track")
                if st.button("הסרה מהמעקב",key="remove"+pid):
                    c.execute("DELETE FROM mm_tracking WHERE uid=%s AND pid=%s",(uid,pid))
                    record("remove")
    else:
        new = [o for o in items if o["visible_since"] and o["visible_since"] > last]
        a,b,d = st.columns(3)
        a.metric("חדשות מהכניסה הקודמת",len(new))
        b.metric("נשמרו",len(tracking))
        d.metric("בתהליך",sum(0<t["step"]<4 for t in tracking.values()))
        for o in catalog:
            t = tracking.get(o["id"])
            if t and t["reminder"] and t["reminder"] <= today+timedelta(days=7):
                st.info(f"{t['reminder']} • {title(o)} • {t['task'] or STEPS[t['step']]}")
        if not p:
            st.info("מלאו פרופיל כדי לקבל המלצות אישיות.")
            return
        if not items:
            st.info("אין כרגע תקנים מאומתים לבדיקה.")
            return
        ranked = sorted([(assess(p,o),o) for o in items],key=lambda pair:pair[0][0],reverse=True)
        for (rank,_,_),o in ranked:
            if o in new and all(rank[:2]):
                st.success("התאמה חדשה • "+title(o))
        if st.button("בדיקת התאמה ושמירת הדירוג בהיסטוריה",type="primary"):
            result = [{"הזדמנות":title(o),"הערכה":score,"הסבר":notes} for (_,notes,score),o in ranked]
            S.saved_run = True
            record("match",result)
        if S.pop("saved_run",False):
            st.success("הדירוג נשמר בהיסטוריה")
        filtered = search(items)
        for (rank,notes,score),o in ranked:
            if o not in filtered:
                continue
            with st.container(border=True):
                listing(o)
                if score is not None:
                    st.progress(score/100, text=f"ציון מקצועי משוער {score} מתוך 100 • משקל שווה לממוצע, ניסיון, הסמכות ומיומנויות")
                (st.write if rank[0] else st.warning)(notes)
                if o["id"] in tracking:
                    st.caption(STEPS[tracking[o["id"]]["step"]])
                elif st.button("שמירה למעקב",key="save"+o["id"]):
                    c.execute("INSERT INTO mm_tracking(uid,pid,step) VALUES (%s,%s,0)",(uid,o["id"]))
                    record("save")

def admin(db,c,catalog,items,today):
    page = st.radio("ניהול",["מקורות","משתמשים","מדדים ומשוב","שיבוץ קבוצתי"], horizontal=True)
    if page == "שיבוץ קבוצתי":
        return "staff"
    if page == "משתמשים":
        users = rows(c,"SELECT id,email,kind,enabled,real_account FROM mm_users WHERE kind!='admin'")
        if users:
            u = st.selectbox("חשבון",users,format_func=lambda x:x["email"])
            enabled = st.checkbox("פעיל",bool(u["enabled"]))
            real = st.checkbox("חשבון אמיתי",bool(u["real_account"]))
            st.caption("הרשאת מוסד מעניקה גישה לכל מאגר השיבוץ המשותף. יש לאמת את זהות הנציג מחוץ למערכת.")
            staff = st.checkbox("נציג מורשה",u["kind"]=="hospital")
            if st.button("עדכון הרשאות"):
                c.execute("UPDATE mm_users SET enabled=%s,real_account=%s,kind=%s WHERE id=%s AND kind!='admin'",
                          (enabled,real,"hospital" if staff else "candidate",u["id"]))
                commit(db)
        return
    if page == "מדדים ומשוב":
        base = " FROM mm_users u WHERE real_account=1 AND kind='candidate'"
        n = rows(c,"SELECT COUNT(*) n"+base)[0]["n"]
        events = " FROM mm_events e JOIN mm_users u ON u.id=e.uid WHERE real_account=1 AND kind='candidate'"
        stats = {"נרשמו":n,"מאומתות":len(items)}
        for days,label in [(1,"DAU"),(7,"WAU"),(30,"MAU")]:
            stats[label] = rows(c,"SELECT COUNT(DISTINCT uid) n"+events+
                                f" AND happened>=DATE_SUB(NOW(),INTERVAL {days} DAY)")[0]["n"]
        counts = rows(c,"""SELECT COUNT(DISTINCT sid) visits,COUNT(DISTINCT IF(DATE(happened)>DATE(joined),uid,NULL)) retained,
            COUNT(IF(action='match',1,NULL)) runs"""+events)[0]
        stats.update({"חזרו ביום מאוחר יותר":f"{counts['retained']/n:.1%}" if n else "—",
                      "בדיקות":counts["runs"],"ביקורים פעילים למשתמש":round(counts["visits"]/n,2) if n else "—"})
        stats.update(rows(c,"""SELECT COUNT(*) AS 'שמורות', COUNT(IF(step>0,1,NULL)) AS 'מועמדויות'
            FROM mm_tracking JOIN mm_users ON id=uid WHERE real_account=1 AND kind='candidate'""")[0])
        for i,(key,value) in enumerate(stats.items()):
            if i%3==0:
                cols = st.columns(3)
            cols[i%3].metric(key,value)
        st.caption("פעילות כוללת שמירת פרופיל, בדיקת התאמה, עדכון מעקב או משוב. ביקור נספר פעם אחת לכל כניסה עם פעולה.")
        feedback = rows(c,"""SELECT relevance, helpful, clarity, reuse, wishes FROM mm_feedback
            JOIN mm_users ON uid=id WHERE real_account=1 AND kind='candidate'""")
        if feedback:
            frame = pd.DataFrame(feedback)
            frame.columns = ["רלוונטיות","תועלת","בהירות","שימוש חוזר","הצעות"]
            st.subheader(f"שביעות רצון • {len(frame)} משיבים")
            st.bar_chart(frame.iloc[:,:4].mean(),color="#008F92")
            for wish in frame["הצעות"]:
                if wish:
                    st.text(wish)
        return
    st.caption("אימות פתיחה תקף ל־14 יום. יש לבדוק את מועד הסגירה ואת פרטי ההגשה במקור הרשמי.")
    o = st.selectbox("פרסום", [{}]+catalog,format_func=lambda x:
        f"{x['id']} • {title(x)} • {STATES[x['status']]} • {x['source_type']}" if x else "הוספת פרסום")
    if o and o["status"]==1 and o not in items:
        st.warning("האימות אינו בתוקף. הפרסום מוסתר מהציבור עד לבדיקה חוזרת.")
    if o:
        st.caption(f"נבדק {o['checked'] or 'טרם נבדק'}")
        if valid_url(o["source"]):
            st.link_button("בדיקת המקור",o["source"])
    rules = json.loads(o.get("criteria","{}"))
    with st.form("source"+o.get("id","new")):
        inst = st.text_input("מוסד",o.get("institution",""),max_chars=200)
        field = st.text_input("תחום",o.get("field",""),max_chars=150)
        region = st.text_input("אזור",o.get("region",""),max_chars=80)
        source = st.text_input("מקור",o.get("source",""))
        official = st.text_input("כתובת רשמית להגשה",o.get("official",""))
        published = st.date_input("תאריך פרסום אם ידוע",value=o.get("published"),max_value=today)
        status = STATES.index(st.selectbox("זמינות",STATES,index=o.get("status",0)))
        st.write("תנאי סף שפורסמו בלבד")
        data = dict(license=st.checkbox("רישיון ישראלי",rules.get("license",False)),
                    gpa=st.number_input("ממוצע מינימלי",0.,100.,value=rules.get("gpa")),
                    years=st.number_input("שנות ניסיון נדרשות",0.,80.,value=rules.get("years")),
                    certs=split(st.text_input("הסמכות חובה בפסיקים",", ".join(rules.get("certs",[])))),
                    skills=split(st.text_input("מיומנויות חובה בפסיקים",", ".join(rules.get("skills",[])))))
        verified = st.checkbox("בדקתי היום את המקור, הזמינות והתנאים")
        if st.form_submit_button("שמירת בדיקה"):
            if not (verified and inst.strip() and field.strip() and region.strip() and valid_url(source)
                    and (valid_url(official) or (not official and status!=1))):
                st.error("השלימו פרטים ואישור בדיקה. לתקן פתוח נדרש קישור רשמי מאובטח.")
                return
            values = (inst,field,region,source,official,published,today,status,
                      json.dumps({k:v for k,v in data.items() if v},ensure_ascii=False))
            if o:
                c.execute("""UPDATE mm_positions SET institution=%s,field=%s,region=%s,source=%s,official=%s,
                    published=%s,checked=%s,status=%s,criteria=%s,visible_since=IF(%s,NOW(),visible_since),
                    source_type='בדיקה ידנית' WHERE id=%s""",(*values,status==1 and o not in items,o["id"]))
            else:
                c.execute("""INSERT INTO mm_positions(institution,field,region,source,official,published,
                    checked,status,criteria,visible_since,id,source_type)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW(),%s,'בדיקה ידנית')""",(*values,secrets.token_hex(12)))
            commit(db)


def route():
    try:
        if "tidb" not in st.secrets:
            raise FileNotFoundError
        initialize()
        with get_connection() as db, db.cursor() as c:
            catalog = rows(c,"SELECT * FROM mm_positions ORDER BY published DESC,id")
            today = rows(c,"SELECT CURRENT_DATE() AS d")[0]["d"]
            items = [o for o in catalog if available(o,today)]
            if "auth" not in S:
                return home(db,c,items)
            current = rows(c,"SELECT id,email,kind,profile FROM mm_users WHERE id=%s AND enabled=1",(S.auth[0],))
            if not current:
                logout()
            if st.button("התנתקות"):
                logout()
            user = current[0]
            if S.get("active_kind",user["kind"]) != user["kind"]:
                logout()
            S.active_kind = user["kind"]
            if user["kind"]=="candidate":
                return candidate(db,c,user,catalog,items,today)
            if user["kind"]=="admin":
                return admin(db,c,catalog,items,today)
            if user["kind"]=="hospital":
                return "staff"
            logout()
    except (FileNotFoundError, KeyError, pymysql.MySQLError, OSError):
        st.error("השירות אינו זמין כרגע. יש לבדוק את הגדרות TiDB ואת הרשאות הגישה.")
        st.stop()
