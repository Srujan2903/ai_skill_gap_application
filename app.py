import json
import re
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import PyPDF2
import streamlit as st

from database import init_db, verify_user, add_user, save_history, get_history, delete_history

# -----------------------------------------------------
# PAGE SETTINGS
# -----------------------------------------------------
st.set_page_config(page_title="Skill Gap Identification System", page_icon="🤖", layout="wide")
init_db()

# -----------------------------------------------------
# UI THEME
# -----------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;700;800&display=swap');

html, body, [class*="css"] { font-family: 'Manrope', sans-serif; }

.stApp {
    background: radial-gradient(circle at 10% 10%, #1a1f32 0%, #111526 45%, #0d111b 100%);
    color: #e5e7eb;
}

.block-container { max-width: 1150px; padding-top: 1.2rem; padding-bottom: 2rem; }

.hero {
    background: linear-gradient(120deg, #0f172a 0%, #1e293b 55%, #0f3d8c 100%);
    border-radius: 16px;
    padding: 1.1rem 1.4rem;
    border: 1px solid rgba(148,163,184,0.22);
}

.hero h1 { margin: 0; color: #f8fafc; font-weight: 800; }
.hero p { margin: 0.45rem 0 0; color: #cbd5e1; }

.card {
    background: rgba(15,23,42,0.75);
    border: 1px solid rgba(148,163,184,0.18);
    border-radius: 14px;
    padding: 0.95rem;
}

.card-title { color: #f8fafc; font-weight: 700; margin-bottom: 0.5rem; }

.pill {
    display: inline-block;
    margin: 0.2rem;
    padding: 0.3rem 0.62rem;
    border-radius: 999px;
    font-size: 0.84rem;
    border: 1px solid;
    font-weight: 600;
}
.pill-neutral { background: rgba(30,58,138,0.25); border-color: rgba(147,197,253,0.35); }
.pill-gap { background: rgba(153,27,27,0.3); border-color: rgba(252,165,165,0.35); }

.course {
    background: rgba(15,23,42,0.72);
    border: 1px solid rgba(148,163,184,0.2);
    border-radius: 10px;
    padding: 0.75rem;
    margin-bottom: 0.65rem;
}
</style>
""", unsafe_allow_html=True)


# -----------------------------------------------------
# HELPERS
# -----------------------------------------------------
@st.cache_data
def load_json(path):
    with Path(path).open("r", encoding="utf-8") as f:
        return json.load(f)

def normalize_space(text):
    return re.sub(r"\s+", " ", text).strip().lower()

def all_known_skills(skills_db):
    out = set()
    for v in skills_db.values():
        for item in v:
            out.add(normalize_space(item))
    return sorted(out, key=len, reverse=True)

def extract_skills(text, known_skills):
    text = f" {normalize_space(text)} "
    return sorted({s for s in known_skills if re.search(rf'(?<!\w){re.escape(s)}(?!\w)', text)})

def get_skill_gaps(resume, job):
    return sorted(set(job) - set(resume))

def calculate_match_percentage(resume, job):
    if not job:
        return 0.0
    return round((len(set(resume) & set(job)) / len(job)) * 100, 2)

def recommend_courses(gaps, course_map):
    return {g: course_map.get(g, ["No course available"]) for g in gaps}

def parse_resume_pdf(file):
    try:
        r = PyPDF2.PdfReader(file)
        return "\n".join([p.extract_text() for p in r.pages if p.extract_text()])
    except:
        return ""


# -----------------------------------------------------
# GAUGE
# -----------------------------------------------------
def draw_gauge(percent):
    percent = float(percent)
    fig, ax = plt.subplots(figsize=(4.3, 2.4))
    ax.axis("off")

    theta = np.linspace(np.pi, 0, 300)

    for angle in theta:
        ax.plot([np.cos(angle)], [np.sin(angle)], marker="o", markersize=10, color="#1e293b")

    active = int(len(theta) * percent / 100)
    for angle in theta[:active]:
        ax.plot([np.cos(angle)], [np.sin(angle)], marker="o", markersize=10, color="#00c2ff")

    pointer = np.pi * (1 - percent / 100)
    ax.plot([0, 0.9*np.cos(pointer)], [0, 0.9*np.sin(pointer)], color="black", linewidth=3)

    ax.text(0, -0.35, f"{percent:.1f}%", fontsize=26, color="white", ha="center", weight="bold")

    ax.set_xlim(-1.2, 1.2)
    ax.set_ylim(-0.4, 1.1)
    return fig


def render_pills(items, cls):
    if not items:
        st.caption("None")
        return
    html = "".join([f'<span class="pill {cls}">{i}</span>' for i in items])
    st.markdown(html, unsafe_allow_html=True)


# -----------------------------------------------------
# LOGIN / SIGNUP
# -----------------------------------------------------
def login_screen():
    st.title("🔐 Login")
    u = st.text_input("Username")
    p = st.text_input("Password", type="password")

    if st.button("Login", use_container_width=True):
        if verify_user(u, p):
            st.session_state.logged_in = True
            st.session_state.username = u
            st.rerun()
        else:
            st.error("Invalid username or password")

def signup_screen():
    st.title("📝 Create Account")
    u = st.text_input("Choose Username")
    p = st.text_input("Choose Password", type="password")

    if st.button("Sign Up", use_container_width=True):
        if add_user(u, p):
            st.success("Account created! Login now.")
        else:
            st.error("Username already exists")


# -----------------------------------------------------
# DASHBOARD
# -----------------------------------------------------
def dashboard():

    # Sidebar Logout
    st.sidebar.title("Menu")
    st.sidebar.subheader(f"👋 Welcome, {st.session_state.username}")
    if st.sidebar.button("Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.username = None
        st.rerun()

    st.markdown("""
    <div class="hero">
      <h1>AI Skill Gap Identification</h1>
      <p>Evaluate skill alignment and receive targeted learning recommendations.</p>
    </div>
    """, unsafe_allow_html=True)

    skills_db = load_json("data/skills.json")
    course_map = load_json("data/course_map.json")
    known_skills = all_known_skills(skills_db)

    tab1, tab2 = st.tabs(["📊 Dashboard", "🕒 History"])

    # ---------------- DASHBOARD TAB ----------------
    with tab1:
        c1, c2 = st.columns(2)

        with c1:
            st.markdown('<div class="card"><div class="card-title">Resume Input</div>', unsafe_allow_html=True)
            resume_file = st.file_uploader("Upload Resume (PDF)", type=["pdf"])
            resume_text = st.text_area("Or paste resume text", height=240)
            st.markdown("</div>", unsafe_allow_html=True)

        with c2:
            st.markdown('<div class="card"><div class="card-title">Job Description</div>', unsafe_allow_html=True)
            job_text = st.text_area("Paste job description", height=300)
            st.markdown("</div>", unsafe_allow_html=True)

        if st.button("Analyze", use_container_width=True):

            if resume_file:
                parsed = parse_resume_pdf(resume_file)
                if parsed:
                    resume_text = parsed

            if not resume_text or not job_text:
                st.error("Please provide resume and job description.")
                return

            resume_skills = extract_skills(resume_text, known_skills)
            job_skills = extract_skills(job_text, known_skills)
            gaps = get_skill_gaps(resume_skills, job_skills)
            matched = sorted(set(resume_skills) & set(job_skills))
            match_percent = calculate_match_percentage(resume_skills, job_skills)
            courses = recommend_courses(gaps, course_map)

            save_history(st.session_state.username, resume_skills, job_skills, matched, gaps, match_percent)

            m1, m2, m3 = st.columns(3)
            m1.metric("Match %", f"{match_percent}%")
            m2.metric("Matched", len(matched))
            m3.metric("Gaps", len(gaps))

            center = st.columns([1,2,1])[1]
            with center:
                st.pyplot(draw_gauge(match_percent))

            col1, col2 = st.columns(2)
            with col1:
                st.markdown('<div class="card"><div class="card-title">Resume Skills</div>', unsafe_allow_html=True)
                render_pills(resume_skills, "pill-neutral")
                st.markdown('</div>', unsafe_allow_html=True)

            with col2:
                st.markdown('<div class="card"><div class="card-title">Job Required Skills</div>', unsafe_allow_html=True)
                render_pills(job_skills, "pill-neutral")
                st.markdown('</div>', unsafe_allow_html=True)

            st.markdown('<div class="card"><div class="card-title">Missing Skills</div>', unsafe_allow_html=True)
            render_pills(gaps, "pill-gap")
            st.markdown('</div>', unsafe_allow_html=True)

            st.subheader("Recommended Courses")
            if gaps:
                for g, recs in courses.items():
                    st.markdown('<div class="course">', unsafe_allow_html=True)
                    st.markdown(f"### {g.title()}")
                    for r in recs:
                        st.write(f"- {r}")
                    st.markdown('</div>', unsafe_allow_html=True)
            else:
                st.success("Great! No major gaps!")

    # ---------------- HISTORY TAB ----------------
    with tab2:
        st.subheader("📁 Your Past Analyses")

        history = get_history(st.session_state.username)

        if not history:
            st.info("No previous analyses found.")
        else:
            for row in history:
                entry_id, user, resume_s, job_s, matched_s, gaps_s, percent, time = row

                colA, colB = st.columns([8, 1])

                with colA:
                    exp = st.expander(f"{time} — Match: {percent}%")
                    with exp:
                        st.write("**Resume Skills:**", resume_s)
                        st.write("**Job Skills:**", job_s)
                        st.write("**Matched:**", matched_s)
                        st.write("**Gaps:**", gaps_s)
                        st.write("**Match %:**", percent)

                with colB:
                    if st.button("🗑️", key=f"delete_{entry_id}", help="Delete this record"):
                        delete_history(entry_id)
                        st.success("Deleted successfully!")
                        st.rerun()


# -----------------------------------------------------
# MAIN ROUTER
# -----------------------------------------------------
def main():
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False

    if not st.session_state.logged_in:
        choice = st.sidebar.radio("Navigation", ["Login", "Sign Up"])
        login_screen() if choice == "Login" else signup_screen()
    else:
        dashboard()

if __name__ == "__main__":
    main()