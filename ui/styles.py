import streamlit as st


def inject_rtl_style():
    st.markdown(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=Rubik:wght@400;500;600;700&display=swap');
:root {--navy:#0D47A1;--ink:#10294b;--muted:#49647e;--line:#d9e7f6}
.stApp {direction:rtl;color:var(--ink);background:linear-gradient(150deg,#e6f4ff 0,#f6faff 420px,#f8fafc)}
.stApp :is(p,button,label,input,h1,h2,h3,h4,h5,li,textarea,table,[data-baseweb=select],[data-testid=stMetricValue]){font-family:Rubik,Arial,sans-serif}
.block-container{max-width:1240px;padding:4rem 2.5rem 5rem}
h1,h2,h3,h4,h5{letter-spacing:-.025em;color:var(--navy)}
[data-testid=stVerticalBlockBorderWrapper]>div:first-child,[data-testid=stForm], [data-testid=stMetric],details {
 background:white;border-radius:18px;border:1px solid var(--line);box-shadow:0 5px 20px #194e8610}
[data-testid=stMetric]{padding:16px 20px;border-top:3px solid #7DD3FC}
[data-testid=stMetricValue]{color:var(--navy);font-weight:600;direction:ltr;text-align:right}
[data-testid=stMetricLabel] p {color:var(--muted)}
.st-key-header{background:white;border:1px solid var(--line);padding:.7rem 1.3rem;border-radius:20px;box-shadow:0 5px 22px #10416b0a}
.st-key-header img{max-width:100%;object-fit:contain}
.st-key-header p{margin:0}
.mm-role,.mm-pill,.mm-badge{display:inline-block;border-radius:30px;background:#e2f1ff;color:#104898;padding:4px 12px;font-size:.86rem;font-weight:500}
.mm-pill.pass,.mm-badge.ok{color:#08674d;background:#e1faf3}
.mm-pill.fail,.mm-badge.bad{color:#962338;background:#ffedf1}
.mm-section,.mm-kv,.mm-badges{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:8px 0 15px}
.mm-section-icon{background:#eaf4ff;padding:10px;border-radius:12px}
.mm-section h4,.mm-section p{padding:0;margin:0}
.mm-section-cap,.mm-empty p{color:var(--muted)}
.mm-empty{background:#f4f9ff;border:1px dashed #b5cee9;padding:1.5rem;text-align:center;border-radius:14px}
.medmatch-table-wrap{overflow:auto;border-radius:12px;border:1px solid var(--line);background:white}
.medmatch-table{width:100%;border-collapse:collapse;direction:rtl}
.medmatch-table :is(th,td){text-align:right;padding:12px 16px;border:0;border-bottom:1px solid #eaf0f7;white-space:nowrap}
.medmatch-table th{background:#e8f3ff;color:var(--navy);font-weight:600}
.medmatch-table tr:hover{background:#f5faff}
button[kind=primary],button[kind=primaryFormSubmit]{background:#1156af;border:0}
.stApp button{border-radius:11px}
[data-baseweb=tab-list]{gap:1.2rem;overflow-x:auto}
[data-baseweb=tab]{white-space:nowrap}
[data-baseweb=tab][aria-selected=true]{color:var(--navy);font-weight:600}
[data-baseweb=tab-highlight]{background:#1565c0}
[data-baseweb=input],textarea{direction:rtl}
input[type=password],input[aria-label*="דוא״ל"]{direction:ltr}
[data-testid=stPlotlyChart]{direction:ltr}
.mm-hero {background:linear-gradient(120deg,#0D47A1,#126eb7);padding:32px;border-radius:22px;color:white}
.mm-hero h1{color:white;font-size:2.1rem;padding:0 0 12px}
.mm-hero p{font-size:1.08rem;line-height:1.65;margin:0;max-width:55ch}
@media (max-width: 768px){
.block-container{padding:3.8rem .9rem 3rem}
.mm-hero{padding:22px}.mm-hero h1{font-size:1.6rem}
.medmatch-table :is(th,td){padding:9px}
[data-testid=stMetric]{padding:10px 14px}
.st-key-header{padding:.7rem}
.mm-section{align-items:start;flex-wrap:nowrap}
}
</style>""",
        unsafe_allow_html=True,
    )
