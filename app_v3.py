
from pathlib import Path
import re
import logging
import sqlite3
import uuid
import json
from contextlib import closing
import streamlit.components.v1 as components
from datetime import datetime, timezone
import pandas as pd
import streamlit as st
from recommender import MovieMatch, DISCOVERY_BANDS, display_title
from groq_helper import explain

# Page setup
st.set_page_config(page_title="MovieMatch", page_icon="🎬", layout="wide", initial_sidebar_state="expanded")
  
# Styling
st.markdown("""
<style>
.stApp {background: #FAF8F4; color: #292725;}
.block-container {max-width: 1120px; padding-top: 2rem; padding-bottom: 4rem;}
h1, h2, h3 {color: #292725; letter-spacing: -0.025em;}
p, label {color: #49443F;}

div.stButton button {border-radius: 12px !important; min-height: 45px; font-weight: 600;}
div.stButton button[kind="secondary"] {background: #FFFFFF !important; border: 1px solid #DED6CD !important;}
div.stButton button[kind="secondary"], div.stButton button[kind="secondary"] * {color: #292725 !important;}
div.stButton button[kind="secondary"]:hover {background: #FFFFFF !important; border-color: #8F3547 !important;}
div.stButton button[kind="secondary"]:hover * {color: #8F3547 !important;}
div.stButton button[kind="primary"] {background: #8F3547 !important; border: 1px solid #8F3547 !important;}
div.stButton button[kind="primary"], div.stButton button[kind="primary"] * {color: #FFFFFF !important;}
div.stButton button[kind="primary"]:hover {background: #75283A !important;}
div[data-testid="stTabs"] button[aria-selected="true"] {color: #8F3547 !important;}

div.st-key-mode_personal button, div.st-key-mode_beginner button {min-height: 100px; border-radius: 15px !important; white-space: pre-line;}
div.st-key-mode_personal button[kind="primary"], div.st-key-mode_beginner button[kind="primary"] {background: #8F3547 !important; border: 2px solid #8F3547 !important;}
div.st-key-mode_personal button[kind="primary"] *, div.st-key-mode_beginner button[kind="primary"] * {color: #FFFFFF !important;}
div.st-key-mode_personal button[kind="secondary"], div.st-key-mode_beginner button[kind="secondary"] {background: #FFFFFF !important; border: 1px solid #DED6CD !important;}
div.st-key-mode_personal button[kind="secondary"] *, div.st-key-mode_beginner button[kind="secondary"] * {color: #292725 !important;}

div[data-testid="stTabs"] [data-baseweb="tab-highlight"] {background-color:#8F3547 !important;}
div.st-key-mode_personal button p, div.st-key-mode_beginner button p {white-space:pre-line !important;}
div.st-key-mode_personal button [data-testid="stMarkdownContainer"], div.st-key-mode_beginner button [data-testid="stMarkdownContainer"] {display:flex; flex-direction:column; gap:8px; align-items:center;}
div.st-key-mode_personal button strong, div.st-key-mode_beginner button strong {font-size:1.25rem;}
div.st-key-mode_personal button p, div.st-key-mode_beginner button p {font-size:.85rem; font-weight:400; margin:0 !important; text-align:center;}
/* Form submit buttons use a different Streamlit wrapper. */
[data-testid="stFormSubmitButton"] button[kind="primary"] {background:#8F3547 !important; border-color:#8F3547 !important; color:#FFFFFF !important;}
[data-testid="stFormSubmitButton"] button[kind="primary"] * {color:#FFFFFF !important;}
[data-testid="stFormSubmitButton"] button[kind="primary"]:hover {background:#75283A !important;}
/* Keep navigation buttons aligned and feedback controls compact. */
.stApp div.stButton button:disabled {background:#E8E1DA !important; border-color:#DED6CD !important; color:#746D66 !important;}
.stApp div.stButton button:disabled * {color:#746D66 !important; -webkit-text-fill-color:#746D66 !important;}
.stApp div.stButton button[kind="primary"]:not(:disabled) * {color:white !important; -webkit-text-fill-color:white !important;}
.st-key-feedback_panel [data-testid="stVerticalBlock"] {gap:0.55rem;}
.st-key-feedback_panel [data-testid="stCaptionContainer"] p {margin:0 !important;}
.st-key-feedback_panel [data-testid="stRadio"] {margin-bottom:0 !important;}
/* Progress tracker */
.mm-progress {max-width: 340px; margin: 8px 0 26px;}
.mm-progress-header {display: flex; justify-content: space-between; margin-bottom: 9px; font-size: 13px; color: #746D66;}
.mm-progress-header strong {color: #8F3547;}
.mm-bars {display: flex; gap: 5px;}
.mm-bar {height: 5px; flex: 1; border-radius: 8px; background: #E8E1DA;}
.mm-bar.active {background: #8F3547;}
/* Form buttons use a different wrapper from ordinary buttons. */
.stApp [data-testid="stFormSubmitButton"] button,
.stApp [data-testid="stFormSubmitButton"] button * {color:#FFFFFF !important; -webkit-text-fill-color:#FFFFFF !important;}
.stApp [data-testid="stFormSubmitButton"] button {background:#8F3547 !important; border-color:#8F3547 !important;}
.stApp [data-testid="stFormSubmitButton"] button:hover {background:#75283A !important;}
/* Selection is an outline; solid burgundy is reserved for actions. */
.stApp div.st-key-mode_personal button[kind="primary"], .stApp div.st-key-mode_beginner button[kind="primary"] {background:#FFF9FA !important; border:2px solid #8F3547 !important; color:#292725 !important;}
.stApp div.st-key-mode_personal button[kind="primary"]:not(:disabled) *, .stApp div.st-key-mode_beginner button[kind="primary"]:not(:disabled) * {color:#292725 !important; -webkit-text-fill-color:#292725 !important;}
[data-testid="stSidebar"] {background:#F0EBE4;}
.mm-hero {display:flex;align-items:center;gap:2rem;background:#F0EBE4;border-radius:18px;padding:1.6rem;margin-bottom:1.5rem;}
.mm-hero img {width:32%;max-width:240px;border-radius:16px;object-fit:cover;}
.mm-hero h2 {font-size:2rem;margin:0 0 .5rem;}
.mm-hero p {margin:0;}
@media(max-width:600px){.mm-hero{gap:1rem;padding:1rem}.mm-hero h2{font-size:1.4rem}}

.mm-progress {max-width:none;width:100%;}
.mm-cinema {position:relative;overflow:hidden;min-height:260px;display:grid;place-items:center;text-align:center;border-radius:20px;padding:3rem 1.5rem;background:radial-gradient(ellipse at center,#a05b6c 0%,#873247 43%,#542435 100%);isolation:isolate;}
.mm-cinema:before,.mm-cinema:after {content:"";position:absolute;top:0;bottom:0;width:24%;z-index:-1;background:repeating-linear-gradient(95deg,#431b2a66 0%,#a45b7044 15%,#50203088 28%);mask-image:linear-gradient(to right,black,transparent);}
.mm-cinema:before {left:0;} .mm-cinema:after {right:0;transform:scaleX(-1);}
.mm-cinema h1 {font-family:Georgia,serif;font-size:clamp(2rem,4vw,3.4rem);font-weight:500;color:#fff5e8!important;margin:0 0 .65rem;letter-spacing:-.035em;}
.mm-cinema p {color:#f4e3e6!important;margin:0;font-size:1.05rem;}
.mm-section {display:flex;align-items:center;gap:.7rem;margin:1.8rem 0 .4rem;}
.mm-section > .mm-number {background:#873247;color:white;border-radius:50%;width:30px;height:30px;display:grid;place-items:center;font-weight:600;flex:none;}
.mm-section h2 {font-size:1.5rem;margin:0;padding:0;}
.mm-card {border:1px solid #ded6cd;background:#fffdfa;border-radius:12px;padding:1rem 1.1rem;min-height:115px;}
.mm-card h3 {font-size:1rem;margin:.2rem 0;padding:0;}.mm-card p {font-size:.92rem;margin:.35rem 0 0;}.mm-card small {color:#776960;}.mm-icon {color:#873247;font-size:1.35rem;}
.mm-spectrum-label {display:flex;justify-content:space-between;font-size:.8rem;color:#746d66;}.mm-spectrum {height:7px;border-radius:8px;background:linear-gradient(90deg,#e0cbd0,#873247);margin:.4rem 0 .8rem;}
.stApp div[class*="st-key-finding_"] button[kind="primary"] {background:#f5e9ec!important;border:2px solid #873247!important;}
.stApp div[class*="st-key-finding_"] button[kind="primary"] * {color:#873247!important;-webkit-text-fill-color:#873247!important;}
.stApp div[class*="st-key-finding_"] button p {white-space:pre-line;text-align:left;}

.mm-section {margin:2.6rem 0 1rem;gap:.8rem;}
.mm-heading {font-size:1.55rem;font-weight:700;line-height:1.25;min-width:0;}
.mm-card {height:100%;box-sizing:border-box;min-height:145px;}
.mm-icon svg {width:26px;height:26px;display:block;}
.mm-stack {display:grid;gap:14px;}
.mm-stack .mm-card {min-height:0;}
.mm-tag {display:inline-block;border-radius:20px;padding:3px 10px;background:#f3e3e7;color:#873247;font-size:.78rem;}
.mm-tag.baseline {background:#e1eee4;color:#315d45;}
.mm-data {border:1px solid #ded6cd;border-radius:14px;background:#fffdfa;padding:20px;margin-bottom:18px;}
.mm-data-grid {display:grid;grid-template-columns:repeat(3,1fr);gap:12px;text-align:center;margin:18px 0;}
.mm-data-grid strong {display:block;font-size:clamp(1.2rem,3vw,2rem);color:#873247;}
.mm-data small {color:#746d66;}
.mm-banner {width:100%;display:block;border-radius:14px;}
.stApp div[class*="st-key-finding_"] button {min-height:100px;}
.stApp div[class*="st-key-finding_"] button[kind="primary"]:not(:disabled) * {color:#873247!important;-webkit-text-fill-color:#873247!important;}
.mm-walk {margin:12px 0;}
</style>
""", unsafe_allow_html=True)

# Load recommendation engine
# Reuse the loaded engine across Streamlit reruns instead of rebuilding it each time.
@st.cache_resource
def load_model():
    return MovieMatch(Path(__file__).resolve().parent / "data")

try:
    model = load_model()
except Exception as e:
    logging.exception("Catalog load failed")
    st.error("MovieMatch could not load its catalog. Refresh the page or contact the app maintainer.")
    st.stop()

# Session state
# Keep the user's choices and ratings as they move between screens.
defaults = {
    "step": 1, "mode": "personal", "ratings": {},
    "level": "Under the Radar", "runtime_choice": "No time limit",
    "count": 3, "results": None, "result_mode": "",
    "result_signature": None, "explanations": {}, "show_results": False, "feedback_id": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# Helper functions
# Old matches no longer apply once the user changes a preference or rating.
def clear_results():
    st.session_state.results = None
    st.session_state.result_mode = ""
    st.session_state.result_signature = None
    st.session_state.explanations = {}
    st.session_state.show_results = False
    st.session_state.feedback_id = None

def select_mode(value):
    if st.session_state.mode != value:
        st.session_state.mode = value
        clear_results()

def request_top():
    st.session_state.scroll_top = True

def next_step():
    request_top()
    st.session_state.step = min(3, st.session_state.step + 1)

def previous_step():
    request_top()
    st.session_state.step = max(1, st.session_state.step - 1)
    if st.session_state.step == 2:
        st.session_state.pop("count_widget", None)
        st.session_state.pop("runtime_widget", None)

def update_level():
    st.session_state.level = st.session_state.level_selector
    clear_results()

def update_rating(mid):
    value = st.session_state[f"rate_{mid}"]
    if value == "Not watched":
        st.session_state.ratings.pop(mid, None)
    else:
        st.session_state.ratings[mid] = float(value.split()[0])
    clear_results()

def remove_rating(mid):
    st.session_state.ratings.pop(mid, None)
    st.session_state.pop(f"rate_{mid}", None)
    clear_results()

def add_search_rating(mid, rating):
    st.session_state.ratings[int(mid)] = float(rating)
    st.session_state[f"rate_{mid}"] = f"{rating:g} ★"
    clear_results()

def adjust_preferences():
    request_top()
    st.session_state.show_results = False
    st.session_state.step = 2
    st.session_state.level_selector = st.session_state.level
    st.session_state.pop("count_widget", None)
    st.session_state.pop("runtime_widget", None)

# Save widget choices separately so they survive when the widgets disappear.
def sync_count():
    st.session_state.count = int(st.session_state.count_widget)
    clear_results()

def sync_runtime():
    st.session_state.runtime_choice = st.session_state.runtime_widget
    clear_results()

# Compare the current choices with those used to generate the saved results.
def current_signature():
    ratings = st.session_state.ratings if st.session_state.mode == "personal" else {}
    return (st.session_state.mode, st.session_state.level, st.session_state.runtime_choice, st.session_state.count, tuple(sorted(ratings.items())))

def format_runtime(value):
    try:
        if pd.notna(value) and float(value) > 0:
            return f"{int(float(value))} min"
    except (TypeError, ValueError):
        pass
    return "Runtime unavailable"

def recommendation_label(source):
    labels = {
        "Popularity baseline": "General recommendation · Not personalized",
        "Genre-based": "Personalized using genre preferences",
        "Collaborative filtering": "Personalized using similar viewers",
        "Hybrid (CF + genre)": "Personalized using similar viewers and genres"
    }
    return labels.get(source, source or "Recommendation")

# Movie catalog
def readable_title(value):
    if not isinstance(value, str) or not value.strip(): return "Title unavailable"
    value = value.strip()
    match = re.match(r"^(.*), (The|An|A)(\s*\(\d{4}\))?$", value, re.IGNORECASE)
    if match: return f"{match.group(2)} {match.group(1)}{match.group(3) or ''}"
    return value

# Use movie IDs to look up consistent, full display titles.
catalog = model.movies.drop_duplicates("movieId").copy()
catalog["display_title"] = catalog["display_title"].fillna(catalog["title"].map(display_title)) if "display_title" in catalog else catalog["title"].where(catalog["title"].notna(), catalog["clean_title"]).map(display_title)
movie_titles = dict(zip(catalog["movieId"].astype(int), catalog["display_title"]))

def result_title(movie):
    mid = movie.get("movieId")
    try:
        if int(mid) in movie_titles: return movie_titles[int(mid)]
    except (ValueError, TypeError): pass
    return readable_title(movie.get("title") or movie.get("clean_title"))

# Persist preferences separately from widgets that disappear between steps.
st.session_state.count = max(1, min(5, int(st.session_state.count)))


# Store anonymous list-level feedback locally; never treat it as movie ratings.
DB = Path(__file__).resolve().parent / "feedback_v2.sqlite3"
MODEL_VERSION = "v2-existing-recommender"
MIN_FEEDBACK = 30

def connect_feedback():
    con = sqlite3.connect(DB, timeout=5)
    con.execute("CREATE TABLE IF NOT EXISTS feedback (id TEXT PRIMARY KEY, timestamp TEXT, style TEXT, method TEXT, movie_ids TEXT, requested INTEGER, returned INTEGER, watched INTEGER, stars INTEGER, version TEXT)")
    # Add new fields without deleting feedback from earlier versions.
    with con:
        con.execute("BEGIN IMMEDIATE")
        columns = {row[1] for row in con.execute("PRAGMA table_info(feedback)")}
        for name, dtype in [("mode", "TEXT"), ("specific_stars", "INTEGER")]:
            if name not in columns:
                con.execute(f"ALTER TABLE feedback ADD COLUMN {name} {dtype}")
    return con

def save_feedback(fid, watched, stars, specific):
    rows = st.session_state.results
    n = len(rows)
    if not fid or not 1 <= n <= 5 or not isinstance(watched, int) or not 0 <= watched <= n or stars not in range(1, 6) or specific not in range(1, 6) or st.session_state.mode not in ("personal", "beginner"):
        raise ValueError("Invalid feedback")
    with closing(connect_feedback()) as con, con:
        cur = con.execute("INSERT OR IGNORE INTO feedback (id, timestamp, style, method, movie_ids, requested, returned, watched, stars, version, mode, specific_stars) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (fid, datetime.now(timezone.utc).isoformat(), st.session_state.level, st.session_state.result_mode, json.dumps([int(m["movieId"]) for m in rows]), st.session_state.count, n, watched, stars, MODEL_VERSION, st.session_state.mode, specific))
        return cur.rowcount == 1

def feedback_exists(fid):
    with closing(connect_feedback()) as con, con:
        return con.execute("SELECT 1 FROM feedback WHERE id = ?", (fid,)).fetchone() is not None

def start_over():
    request_top()
    clear_results()
    st.session_state.step = 1
    st.session_state.mode = "personal"
    st.session_state.ratings = {}
    for key in list(st.session_state):
        if key.startswith("rate_") or key in ("count_widget", "runtime_widget", "level_selector", "search_movie", "search_rating", "movie_search_query"):
            st.session_state.pop(key, None)

def safe_text(value, default=""):
    return value.strip() if isinstance(value, str) and value.strip() and value.lower() != "nan" else default

def show_poster(movie):
    url = safe_text(movie.get("poster_url"))
    if url.startswith("https://"):
        try:
            st.image(url, use_container_width=True)
            return
        except Exception:
            logging.warning("Poster could not be rendered")
    st.caption("Poster unavailable")

def fallback_explanation(movie):
    source = movie.get("recommendation_source")
    genres = safe_text(movie.get("genres"), "").replace("|", ", ")
    if source == "Genre-based":
        profile = model.genre_profile(st.session_state.ratings)
        matched = [g for g in genres.split(", ") if profile.get("genre_" + g, 0) > 0]
        reason = "Your ratings suggest an interest in " + ", ".join(matched) + ", which this movie shares." if matched else "This movie was ranked using the genre preferences inferred from your ratings."
    elif source in ("Collaborative filtering", "Hybrid (CF + genre)"):
        reason = "This movie was ranked using ratings from viewers with similar tastes."
    else:
        reason = "This movie was ranked using historical audience ratings in your selected discovery style, not personal preferences."
    return reason + (f" Genres: {genres}." if genres else " Genre details are unavailable.")

def render_results():
    rows = st.session_state.results
    st.subheader("Your movie matches")
    st.caption(f"{st.session_state.level} · {st.session_state.runtime_choice} · {len(rows)} of {st.session_state.count} requested")
    if not rows:
        st.warning("No movies fit these settings. Try another discovery style or remove the viewing-time limit.")
        return
    if len(rows) < st.session_state.count:
        st.info("Only these movies meet your filters. Adjust your preferences for more options.")
    try:
        api_key = st.secrets.get("GROQ_API_KEY")
    except Exception:
        api_key = None
    liked = [movie_titles[mid] for mid, rating in st.session_state.ratings.items() if rating >= 3.5 and mid in movie_titles] if st.session_state.mode == "personal" else []
    for i, movie in enumerate(rows, 1):
        mid = int(movie["movieId"])
        with st.container(border=True):
            left, right = st.columns([1, 3], gap="large")
            with left:
                show_poster(movie)
            with right:
                st.subheader(f"{i}. {result_title(movie)}")
                st.caption(f"{safe_text(movie.get('genres'), 'Genres unavailable').replace('|', ' · ')} · {format_runtime(movie.get('runtime'))}")
                source = movie.get("recommendation_source", "")
                st.caption(recommendation_label(source))
                st.write(safe_text(movie.get("overview"), "Synopsis unavailable."))
                if st.button("Why this movie?", key=f"explain_{mid}"):
                    try:
                        with st.spinner("Preparing your explanation..."):
                            explanation, ai = explain(movie, liked if source != "Popularity baseline" else [], api_key)
                        st.session_state.explanations[mid] = (explanation if ai and safe_text(explanation) else fallback_explanation(movie), bool(ai and safe_text(explanation)))
                    except Exception:
                        logging.exception("Explanation failed")
                        st.session_state.explanations[mid] = (fallback_explanation(movie), False)
                if mid in st.session_state.explanations:
                    explanation, ai = st.session_state.explanations[mid]
                    st.write(explanation)
                    st.caption("AI-generated explanation" if ai else "Model-based explanation · AI unavailable")
    render_feedback(len(rows))

def render_feedback(n):
    fid = st.session_state.feedback_id
    if not fid:
        fid = st.session_state.feedback_id = uuid.uuid4().hex
    st.subheader("How did we do?")
    st.caption("Optional feedback helps us improve. We store your list and answers without your name or contact details.")
    try:
        if feedback_exists(fid):
            st.success("Thanks! Your feedback has been recorded.")
            return
    except Exception:
        logging.exception("Feedback storage unavailable")
        st.warning("Feedback storage is unavailable. Your matches are still available; try submitting later.")
        return
    with st.container(border=True, key="feedback_panel"):
        # Live widgets let us enable submission only after all three answers are chosen.
        watched = st.selectbox(f"How many of these {n} movies had you already watched?", [None] + list(range(n + 1)), format_func=lambda x: "Choose a number" if x is None else str(x), key=f"watched_{fid}")
        stars = st.radio("Overall, how satisfied are you with these recommendations? (1 = Very dissatisfied, 5 = Very satisfied)", [1, 2, 3, 4, 5], index=None, horizontal=True, format_func=lambda x: f"{x} ★", key=f"overall_{fid}")
        # Keep overall satisfaction comparable, but ask about the goal of each mode too.
        question = "How well do these movies match your personal taste? (1 = Not at all, 5 = Extremely)" if st.session_state.mode == "personal" else "How interesting are these movies to you as new discoveries? (1 = Not at all, 5 = Extremely)"
        specific = st.radio(question, [1, 2, 3, 4, 5], index=None, horizontal=True, format_func=lambda x: f"{x} ★", key=f"specific_{fid}")
        status, submit = st.columns([2, 1])
        answered = sum(x is not None for x in (watched, stars, specific))
        status.caption(f"{answered} of 3 questions answered")
        if submit.button("Submit Feedback", icon=":material/send:", key=f"submit_{fid}", type="primary", disabled=answered != 3, use_container_width=True):
            if watched is None or stars is None or specific is None:
                st.warning("Choose a watched count and answer both rating questions before submitting.")
            else:
                try:
                    save_feedback(fid, watched, stars, specific)
                    st.rerun()
                except Exception:
                    logging.exception("Feedback save failed")
                    st.error("We couldn't save your feedback. Please try again; your recommendations are unchanged.")

def render_monitoring():
    st.caption("Monitor viewer feedback, investigate potential drift, and assess opportunities to improve the model. The dashboard and CSV export are public; local feedback may be lost on redeployment, so export a backup regularly.")
    selected = st.radio("Recommendation mode", ["All feedback", "Match My Taste", "Surprise Me"], horizontal=True, key="monitor_mode")
    with st.container(border=True):
        st.markdown("**Average satisfaction benchmark**")
        threshold = st.slider("Target (set by technical staff)", 1.0, 5.0, 4.0, 0.1, key="monitor_threshold", help="30 responses is an operational minimum, not a statistical guarantee. Satisfaction alone cannot establish drift.")
        try:
            with closing(connect_feedback()) as con, con:
                df = pd.read_sql_query("SELECT * FROM feedback", con)
        except Exception:
            logging.exception("Monitoring read failed")
            st.error("Feedback data is unavailable. Contact the maintainer and retry; no performance assessment can be made.")
            return
        if df.empty:
            st.info("No feedback yet. Submit feedback after a recommendation to populate this dashboard.")
            return
        df = df[(df.stars.between(1, 5)) & (df.returned.between(1, 5)) & (df.watched >= 0) & (df.watched <= df.returned)].copy()
        if df.empty:
            st.warning("No valid feedback records are available. Check the feedback store.")
            return
        # Older records do not always identify the onboarding mode. Keep them in the overall view.
        unknown = ~df["mode"].isin(["personal", "beginner"])
        if unknown.any():
            st.caption(f"{int(unknown.sum())} earlier responses have no recorded mode and appear only in All feedback.")
        if selected != "All feedback":
            df = df[df["mode"] == ("personal" if selected == "Match My Taste" else "beginner")].copy()
        if df.empty:
            st.info(f"No feedback available for {selected}. Collect responses before assessing performance.")
            return
        # All metrics, charts and exports use the same filtered responses.
        avg = df.stars.mean()
        watched_share = df.watched.sum() / df.returned.sum()
        cols = st.columns(4)
        for col, label, value in zip(cols, ["Average satisfaction", "Responses", "Already watched", "Not previously watched"], [f"{avg:.2f} / 5", len(df), f"{watched_share:.0%}", f"{1-watched_share:.0%}"]):
            col.metric(label, value)
        if avg >= threshold:
            st.success("Satisfaction meets the benchmark." + (" Limited feedback so far; continue collecting responses." if len(df) < MIN_FEEDBACK else " Continue monitoring."))
        elif len(df) < MIN_FEEDBACK:
            st.info(f"Below benchmark, but insufficient feedback ({len(df)}/{MIN_FEEDBACK}). Continue collecting responses.")
        else:
            st.error("Model review recommended. Investigate feedback, data quality and potential changes in viewer preferences before updating the model.")
        for mode, label in [("personal", "Taste match"), ("beginner", "Discovery interest")]:
            scores = pd.to_numeric(df.loc[df["mode"] == mode, "specific_stars"], errors="coerce")
            scores = scores[scores.between(1, 5)]
            if len(scores):
                st.caption(f"{label}: {scores.mean():.2f}/5 ({len(scores)} responses)")
        st.download_button("Export feedback CSV", df.to_csv(index=False).encode("utf-8"), f"moviematch_feedback_{selected.lower().replace(' ', '_')}.csv", "text/csv")
    # Keep detailed analytics folded until staff need them.
    with st.expander("Data Analytics", expanded=False):
        df["Watched share"] = pd.cut(df.watched / df.returned, [-0.01, 0, .5, .999999, 1], labels=["0%", "1–50%", "51–99%", "100%"])
        st.markdown(f"**1. Satisfaction distribution: {selected}** · Responses by stars and previously watched share.")
        dist = pd.crosstab(df.stars, df["Watched share"]).reindex(index=range(1, 6), columns=["0%", "1–50%", "51–99%", "100%"], fill_value=0)
        st.bar_chart(dist, height=260)
        st.divider()
        st.markdown(f"**2. Satisfaction by discovery style: {selected}** · Average satisfaction and response count.")
        summary = df.groupby("style").stars.agg(["mean", "count"]).rename(columns={"mean": "Average stars", "count": "Responses"})
        st.bar_chart(summary[["Average stars"]], horizontal=True, height=260)
        st.caption("Responses by style: " + " · ".join(f"{style}: {int(row['Responses'])}" for style, row in summary.iterrows()))
        st.divider()
        st.markdown(f"**3. Satisfaction over time: {selected}** · Daily average against the selected benchmark.")
        df["day"] = pd.to_datetime(df.timestamp, errors="coerce", utc=True).dt.date
        trend = df.groupby("day").stars.mean().rename("Average stars").to_frame()
        if len(trend) >= 2:
            trend["Benchmark"] = threshold
            st.line_chart(trend, height=260)
        else:
            st.caption("Collect feedback on more than one day to see a trend.")
        st.divider()
        st.markdown(f"**4. Satisfaction by previously watched share: {selected}**")
        watched_summary = df.groupby("Watched share", observed=True).stars.agg(["mean", "count"])
        st.bar_chart(watched_summary[["mean"]].rename(columns={"mean": "Average stars"}), horizontal=True, height=260)
        st.caption("Responses by watched share: " + " · ".join(f"{group}: {int(row['count'])}" for group, row in watched_summary.iterrows()))
        st.caption("Feedback is voluntary and list-level; it is not a movie rating or evidence of viewing caused by MovieMatch.")

# The overview uses saved offline experiment results, not live feedback.
def section_heading(number, title):
    st.markdown(f'<div class="mm-section"><span class="mm-number">{number}</span><div class="mm-heading">{title}</div></div>', unsafe_allow_html=True)


def overview_card(icon, title, text, subtitle=""):
    # Inline SVG icons avoid relying on fonts that may not exist in the browser.
    paths = {"film":"<rect x='3' y='3' width='18' height='18' rx='2'/><path d='M7 3v18M17 3v18M3 8h4m-4 8h4m10-8h4m-4 8h4'/>", "users":"<circle cx='9' cy='8' r='3'/><path d='M3 20v-3a6 6 0 0 1 12 0v3M16 5a3 3 0 0 1 0 6m2 3a5 5 0 0 1 3 5'/>", "data":"<ellipse cx='12' cy='5' rx='8' ry='3'/><path d='M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0'/>", "shield":"<path d='M12 3l8 3v6c0 5-8 9-8 9s-8-4-8-9V6zM8 12l3 3 5-6'/>", "chart":"<path d='M3 3v18h18M6 16l5-6 4 3 6-8'/>"}
    svg = f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{paths.get(icon, paths["film"])}</svg>'
    tag = f'<span class="mm-tag {"baseline" if subtitle == "Baseline model" else ""}">{subtitle}</span>' if subtitle else ""
    st.markdown(f'<div class="mm-card"><div class="mm-icon">{svg}</div><h3>{title}</h3>{tag}<p>{text}</p></div>', unsafe_allow_html=True)


def render_overview():
    # The banner is embedded so deployment does not need another image file.
    st.markdown('<img class="mm-banner" alt="Beyond the blockbusters. Find movies that match your taste, not just what is popular." src="data:image/jpeg;base64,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">', unsafe_allow_html=True)
    section_heading(1, "Purpose")
    a, b = st.columns(2)
    with a:
        overview_card("film", "For streaming platforms", "Unlock more value from licensed movies by connecting overlooked titles with relevant audiences and creating opportunities for viewer retention.")
    with b:
        overview_card("users", "For viewers", "Spend less time browsing and find movies that reflect your interests, from crowd favorites to lesser-known titles.")
    section_heading(2, "How recommendations work")
    st.markdown('<div class="mm-data"><strong>Our data</strong><div class="mm-data-grid"><div><strong>9,742</strong>Movies</div><div><strong>610</strong>Historical viewers</div><div><strong>100,836</strong>Ratings</div></div><small>MovieLens · Ratings 1996–2018 · Known releases 1902–2018 · Movie details from TMDb</small></div>', unsafe_allow_html=True)
    st.markdown("**Our learning methods**")
    left, right = st.columns(2, gap="large")
    with left:
        overview_card("chart", "Popularity", "Ranks movies using average ratings and rating counts.", "Baseline model")
        overview_card("users", "Similar viewers", "Learns from up to 20 viewers using adjusted Pearson correlation.", "Collaborative filtering · KNN")
        overview_card("film", "Genre matching", "Matches genres you like and dislike using cosine similarity.", "Content-based filtering")
        st.markdown("**Our final approach**")
        st.latex(r"S=\alpha S_{CF}+(1-\alpha)S_{Genre}")
        st.caption("Both scores use a 0–1 scale. Validation selected α = 1.0; genre and popularity remain fallbacks.")
    with right:
        st.markdown("**Recommendation logic**")
        st.graphviz_chart('''digraph {
          graph [bgcolor="transparent", rankdir=TB, nodesep=.25, ranksep=.45];
          node [shape=box, style="rounded,filled", fontname="Arial", fontsize=11, color="#B99BA2", fillcolor="#F0E6E5", fontcolor="#51313B", margin=".15,.10"];
          edge [color="#A98D94", fontname="Arial", fontsize=9, fontcolor="#62564E"];
          Start [label="Choose your experience", fillcolor="#873247", fontcolor="white"];
          P [label="Popularity", fillcolor="#DFEBE2", fontcolor="#315D45"]; C [label="Collaborative filtering", fillcolor="#873247", fontcolor="white"];
          G [label="Genre matching"]; F [label="Eligible movies\\nDiscovery style · Viewing time"];
          M [label="Your movie matches", fillcolor="#873247", fontcolor="white"];
          Start -> P [label="Surprise Me"]; Start -> C [label="Match My Taste"];
          C -> G [label="No peer score"]; G -> P [label="No genre signal"];
          C -> F [label="Score available"]; G -> F [label="Signal available"]; P -> F; F -> M;
        }''')
        st.caption("Eligibility filters restrict the catalog before ranking. Fallbacks can apply to individual movies.")
    st.markdown("### How to use MovieMatch")
    with st.container(border=True):
        st.markdown("**Discover Movies**")
        a,b = st.columns(2)
        a.markdown("**Match My Taste**  \nRate at least three movies; include liked and disliked titles if possible.")
        b.markdown("**Surprise Me**  \nExplore without providing ratings.")
        st.caption("Both modes let you choose discovery style, viewing time and number of movies.")
        st.markdown('<div class="mm-spectrum-label"><span>Follow the crowd</span><span>Explore something different</span></div><div class="mm-spectrum"></div>', unsafe_allow_html=True)
        descriptions = {"Popular Picks":"Crowd favorites", "Under the Radar":"Overlooked favorites", "Hidden Gems":"Lesser-known titles", "Deep Cuts":"Niche discoveries"}
        for col, name in zip(st.columns(4), descriptions):
            lo, hi = DISCOVERY_BANDS[name]
            share = f"{lo/610:.1%}+" if hi == float("inf") else f"{lo/610:.1%}–{hi/610:.1%}"
            count = f"{lo}+" if hi == float("inf") else f"{lo}–{hi}"
            with col:
                st.markdown(f"**{name}**")
                st.caption(descriptions[name])
                st.markdown(f"**{share}**")
                st.caption(f"{count} ratings")
        st.caption("Share of historical MovieLens viewers who rated a title, not actual viewership.")

    with st.container(border=True):
        st.markdown("**Model Monitoring**")
        st.write("Track viewer feedback against a satisfaction benchmark and investigate whether the model needs improvement.")

    section_heading(3, "Results")
    st.write("Broader catalog exposure, with a measurable trade-off in recommendation relevance.")
    # Show one finding at a time; coverage is the main business objective.
    if "overview_finding" not in st.session_state: st.session_state.overview_finding = "coverage"
    left,right = st.columns([1,2], gap="large")
    with left:
        for key, label in [("coverage","Catalog coverage · 24.5×\n\nAs many distinct Hidden Gems"),("relevance","Recommendation relevance · 66.7%\n\nOverall Precision@5"),("selection","Model selection · α = 1\n\nPreferred CF weight")]:
            st.button(label, key=f"finding_{key}", type="primary" if st.session_state.overview_finding == key else "secondary", on_click=lambda k=key: st.session_state.update(overview_finding=k), use_container_width=True)
    with right:
        finding = st.session_state.overview_finding
        if finding == "coverage":
            st.markdown("**Catalog coverage by discovery style (%)**")
            st.bar_chart(pd.DataFrame({"Popularity":[77.8,4.2,2.3,1.0],"MovieMatch":[100,68.9,57.2,36.6]}, index=list(descriptions)), color=["#86A993", "#873247"], stack=False, horizontal=True, height=280)
            st.markdown("**What this means**")
            st.write("Streaming platforms can surface more titles within each discovery category, giving overlooked movies more chances to reach relevant viewers.")
            with st.expander("Evaluation details"):
                st.caption("Validation, quality threshold 3.5. Hidden Gems: 147 versus 6 distinct titles; precision 64.3% versus 68.9%. Coverage is exposure, not views.")
        elif finding == "relevance":
            st.markdown("**Performance against the baseline (%)**")
            st.bar_chart(pd.DataFrame({"Popularity":[77.61,10.75],"MovieMatch":[66.74,10.26]}, index=["Precision@5","Recall@5"]), color=["#86A993","#873247"], stack=False, horizontal=True, height=280)
            st.markdown("**What this means**")
            st.write("Popularity remains a strong baseline. Personalization offers viewers more individual discovery, with a measurable relevance trade-off.")
            st.caption("Held-out test ratings. Precision measures relevant picks; recall measures liked titles recovered.")
        else:
            st.markdown("**Selecting the collaborative filtering weight**")
            st.line_chart(pd.DataFrame({"Precision@5 (%)":[56.04,60.66,63.30,65.05,67.91]}, index=pd.Index([0,.25,.5,.75,1],name="CF weight")), color="#873247", height=280)
            st.markdown("**What this means**")
            st.write("Similar viewers provide the strongest personalized signal among the tested weights. Genre matching helps when peer information is limited.")
    st.caption("Offline results do not establish improvements in actual engagement, revenue or retention.")
    section_heading(4, "Responsible implementation")
    for col, card in zip(st.columns(3), [("data","Data limitations","Historical ratings end in 2018; popularity bias and changing tastes can affect relevance."),("shield","Defensive design","Input checks, recommendation fallbacks and model-based explanations when Groq fails."),("chart","Model monitoring","Viewer feedback helps identify potential deterioration, but does not prove drift.")]):
        with col: overview_card(*card)
    st.button("Discover Movies →", type="primary", on_click=open_discovery)

# Keep navigation separate from preference cards and preserve the viewer journey.
def open_discovery():
    st.session_state.page_nav = "Discover Movies (For viewers)"
    request_top()

st.sidebar.title("MovieMatch")
page = st.sidebar.radio("Navigate", ["Overview", "Discover Movies (For viewers)", "Model Monitoring (For technical staff)"], key="page_nav", label_visibility="collapsed", on_change=request_top)
st.sidebar.divider()
st.sidebar.markdown("**Data sources**")
st.sidebar.caption("MovieLens · Ratings 1996–2018 · TMDb · Movie details")
st.sidebar.divider()
st.sidebar.markdown("**Project team**")
st.sidebar.caption("Miya Hu · Leon Pan · Paula Liao")
if st.session_state.pop("scroll_top", False):
    components.html("""<script>try {const d=window.parent.document; const e=d.querySelector('[data-testid=stMain]'); if(e)e.scrollTo(0,0); window.parent.scrollTo(0,0);} catch(e) {}</script>""", height=0)
if page == "Overview":
    render_overview()
elif page == "Discover Movies (For viewers)":
    st.title("Discover Movies")
    st.caption("Find movies that fit your taste and how far you want to explore.")
    # Keep the full results and feedback in the same viewer journey.
    if st.session_state.show_results and st.session_state.results is not None and st.session_state.result_signature == current_signature():
        render_results()
        st.divider()
        a, b, _ = st.columns([1, 2, 2])
        a.button("Adjust Preferences", on_click=adjust_preferences, use_container_width=True)
        b.button("Start Over", type="primary", on_click=start_over, use_container_width=True)

    # Onboarding screen
    else:
        step = st.session_state.step
        bars = "".join(f'<span class="mm-bar {"active" if i <= step else ""}"></span>' for i in range(1, 4))
        st.markdown(f'<div class="mm-progress"><div class="mm-progress-header"><span>Your discovery journey</span><strong>Step {step} of 3</strong></div><div class="mm-bars">{bars}</div></div>', unsafe_allow_html=True)

        # Step 1: Choose mode
        if step == 1:
            st.subheader("How should we find your next movie?")

            a, b = st.columns(2, gap="medium")
            with a:
                st.button("**Match My Taste**\n\nRate movies you've watched", key="mode_personal", type="primary" if st.session_state.mode == "personal" else "secondary", on_click=select_mode, args=("personal",), use_container_width=True)
            with b:
                st.button("**Surprise Me**\n\nExplore without ratings", key="mode_beginner", type="primary" if st.session_state.mode == "beginner" else "secondary", on_click=select_mode, args=("beginner",), use_container_width=True)

            st.write("")
            nav, _ = st.columns([1, 3])
            with nav:
                st.button("Continue →", key="continue_step1", type="primary", disabled=st.session_state.mode is None, on_click=next_step, use_container_width=True)

        # Step 2: Discovery preferences
        elif step == 2:
            st.subheader("What are you in the mood for?")
            st.caption("From familiar favorites to unexpected finds.")
            descriptions = {
                "Popular Picks": "150+ historical ratings. Familiar favorites with more audience feedback.",
                "Under the Radar": "50–149 historical ratings. Established movies you may have overlooked.",
                "Hidden Gems": "25–49 historical ratings. Less familiar titles with encouraging feedback.",
                "Deep Cuts": "10–24 historical ratings. Niche discoveries with more uncertainty."
            }
            st.markdown("**Discovery style**")
            if "level_selector" not in st.session_state:
                st.session_state.level_selector = st.session_state.level
            st.selectbox("Discovery style", list(DISCOVERY_BANDS), key="level_selector", on_change=update_level, label_visibility="collapsed")
            lo, hi = DISCOVERY_BANDS[st.session_state.level]
            total = model.ratings.userId.nunique()
            share = f"{lo/total:.1%} or more" if hi == float("inf") else f"{lo/total:.1%}–{hi/total:.1%}"
            st.caption(descriptions[st.session_state.level] + f" Rated by {share} of {total} historical viewers (not actual viewership).")
            st.divider()
            st.markdown("**Make it yours**")
            # Restore temporary widget keys every time this step is displayed.
            if "runtime_widget" not in st.session_state:
                st.session_state.runtime_widget = st.session_state.runtime_choice
            if "count_widget" not in st.session_state:
                st.session_state.count_widget = int(st.session_state.count)
            a, b = st.columns(2, gap="large")
            with a:
                st.selectbox("Viewing time", ["No time limit", "90 minutes", "120 minutes", "180 minutes"], key="runtime_widget", on_change=sync_runtime, help="Choosing a time limit excludes movies with missing runtimes.")
            with b:
                st.selectbox("Number of movies", [1, 2, 3, 4, 5], key="count_widget", on_change=sync_count)
            st.write("")
            back, forward, _ = st.columns([1, 2, 2])
            with back:
                st.button("← Back", on_click=previous_step, use_container_width=True)
            with forward:
                st.button("Continue →", key="continue_step2", type="primary", on_click=next_step, use_container_width=True)

        # Step 3: Ratings and settings
        else:
            if st.session_state.mode == "personal":
                st.subheader("Tell us what you've watched")
                st.caption("Rate at least 3 movies to personalize your matches. Try including movies you liked and disliked (optional).")
                query = st.text_input("Search a movie you've watched", placeholder="Search by title, e.g. The Matrix", key="movie_search_query", max_chars=120).strip()
                # Search both the cleaned and original titles, without treating input as regex.
                if len(query) >= 2:
                    matches = catalog[(catalog["display_title"].str.contains(query, case=False, regex=False, na=False) | catalog["title"].fillna("").str.contains(query, case=False, regex=False, na=False))].sort_values("display_title").head(15)
                    if matches.empty:
                        st.info("No matching movie found. Try fewer words or another spelling.")
                    else:
                        ids = matches["movieId"].astype(int).tolist()
                        selected = st.selectbox("Movie", ids, format_func=lambda mid: movie_titles[mid], key="search_movie")
                        rating = st.selectbox("Your rating", [None] + [x/2 for x in range(10, 0, -1)], format_func=lambda x: "Choose a rating" if x is None else f"{x:g} ★", key="search_rating")
                        st.button("Add rating", key="add_search", disabled=rating is None, on_click=add_search_rating, args=(selected, rating))
                st.caption("Or choose from these familiar movies")

                # Movie gallery
                # Start with frequently rated movies so users can recognize titles more easily.
                top_ids = model.popularity.sort_values("rating_count", ascending=False).head(20).index
                gallery = catalog[catalog["movieId"].isin(top_ids)].set_index("movieId").reindex(top_ids).dropna(subset=["clean_title"]).reset_index()
                choices = ["Not watched"] + [f"{x/2:g} ★" for x in range(10, 0, -1)]

                for start in range(0, len(gallery), 5):
                    cols = st.columns(5, gap="small")
                    for col, (_, movie) in zip(cols, gallery.iloc[start:start+5].iterrows()):
                        mid = int(movie["movieId"])
                        with col:
                            show_poster(movie)

                            st.write(movie_titles.get(mid, "Title unavailable"))
                            key = f"rate_{mid}"
                            # Restore saved ratings when the gallery is shown again.
                            if key not in st.session_state:
                                existing = st.session_state.ratings.get(mid)
                                st.session_state[key] = f"{existing:g} ★" if existing else "Not watched"

                            st.selectbox("Rating", choices, key=key, label_visibility="collapsed", on_change=update_rating, args=(mid,))

                # Compact rating progress
                count_rated = len(st.session_state.ratings)
                st.markdown("**Your ratings**")
                color = "#37866C" if count_rated >= 3 else "#8F3547"
                st.markdown(f'<div role="progressbar" aria-valuenow="{min(count_rated,3)}" aria-valuemin="0" aria-valuemax="3" style="background:#E8E1DA;border-radius:8px;height:8px"><div style="background:{color};width:{min(count_rated/3,1)*100}%;height:8px;border-radius:8px"></div></div>', unsafe_allow_html=True)
                if count_rated >= 3:
                    st.caption(f"✓ {count_rated} movies rated · Ready for personalized matches")
                else:
                    remaining = 3 - count_rated
                    st.caption(f"{count_rated} of 3 movies rated · Rate {remaining} more {'movie' if remaining == 1 else 'movies'} to continue")

                if count_rated:
                    with st.expander("Review your ratings"):
                        for mid, value in list(st.session_state.ratings.items()):
                            left, right = st.columns([5, 1])
                            left.write(f"{movie_titles.get(mid, mid)} — {value:g} ★")
                            right.button("Remove", key=f"remove_{mid}", on_click=remove_rating, args=(mid,))

            ready = st.session_state.mode == "beginner" or len(st.session_state.ratings) >= 3
            if ready:
                if st.session_state.mode == "personal": st.markdown('<div style="text-align:center;color:#37866C;font-size:24px">↓</div>', unsafe_allow_html=True)
                with st.container(border=True):
                    st.markdown("**Ready to discover?**")
                    a, b, c = st.columns(3)
                    a.markdown(f"Discovery style: **{st.session_state.level}**")
                    b.markdown(f"Viewing time: **{st.session_state.runtime_choice}**")
                    c.markdown(f"Your matches: **{st.session_state.count} movies**")
                    st.caption("Personalized using your ratings" if st.session_state.mode == "personal" else "General picks based on historical audience ratings")

            st.write("")
            back, generate, _ = st.columns([1, 2, 2])
            with back:
                st.button("← Back", on_click=previous_step, use_container_width=True)

            with generate:
                # Only the personalized path requires at least three ratings.
                ready = st.session_state.mode == "beginner" or len(st.session_state.ratings) >= 3

                if st.button("Find My Matches", type="primary", disabled=not ready, use_container_width=True):
                    ratings = st.session_state.ratings.copy() if st.session_state.mode == "personal" else None
                    requested = int(st.session_state.count)
                    st.session_state.count = requested
                    runtime = None if st.session_state.runtime_choice == "No time limit" else int(st.session_state.runtime_choice.split()[0])

                    try:
                        with st.spinner("Finding your movie matches..."):
                            results, method = model.recommend(ratings, level=st.session_state.level, n=requested, max_runtime=runtime)
                        # Check the returned results before showing them as successful matches.
                        if results is None or not isinstance(results, pd.DataFrame):
                            raise ValueError("The recommendation engine returned no usable results.")
                        if "movieId" not in results.columns:
                            raise ValueError("The recommendation results are missing movie identifiers.")
                        results = results.dropna(subset=["movieId"]).drop_duplicates("movieId").head(requested)
                        st.session_state.results = results.to_dict("records")
                        st.session_state.result_mode = method
                        st.session_state.result_signature = current_signature()
                        st.session_state.explanations = {}
                        st.session_state.show_results = True
                        st.session_state.feedback_id = uuid.uuid4().hex
                        request_top()
                        st.rerun()
                    except Exception as e:
                        clear_results()
                        logging.exception("MovieMatch recommendation failure")
                        st.error("We couldn't generate your matches right now. Try a different discovery level or a longer viewing time, then try again. If the problem continues, refresh the app.")

else:
    st.title("Model Monitoring")
    render_monitoring()
