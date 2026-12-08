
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
.mm-section span {background:#873247;color:white;border-radius:50%;width:30px;height:30px;display:grid;place-items:center;font-weight:600;flex:none;}
.mm-section h2 {font-size:1.5rem;margin:0;padding:0;}
.mm-card {border:1px solid #ded6cd;background:#fffdfa;border-radius:12px;padding:1rem 1.1rem;min-height:115px;}
.mm-card h3 {font-size:1rem;margin:.2rem 0;padding:0;}.mm-card p {font-size:.92rem;margin:.35rem 0 0;}.mm-card small {color:#776960;}.mm-icon {color:#873247;font-size:1.35rem;}
.mm-spectrum-label {display:flex;justify-content:space-between;font-size:.8rem;color:#746d66;}.mm-spectrum {height:7px;border-radius:8px;background:linear-gradient(90deg,#e0cbd0,#873247);margin:.4rem 0 .8rem;}
.stApp div[class*="st-key-finding_"] button[kind="primary"] {background:#f5e9ec!important;border:2px solid #873247!important;}
.stApp div[class*="st-key-finding_"] button[kind="primary"] * {color:#873247!important;-webkit-text-fill-color:#873247!important;}
.stApp div[class*="st-key-finding_"] button p {white-space:pre-line;text-align:left;}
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
    st.markdown(f'<div class="mm-section"><span>{number}</span><h2>{title}</h2></div>', unsafe_allow_html=True)


def overview_card(icon, title, text, subtitle=""):
    st.markdown(f'<div class="mm-card"><span class="mm-icon">{icon}</span><h3>{title}</h3>{f"<small>{subtitle}</small>" if subtitle else ""}<p>{text}</p></div>', unsafe_allow_html=True)


def render_overview():
    # The cinema-inspired banner uses CSS, so it does not depend on an external image.
    st.markdown('<div class="mm-cinema"><div><h1>Beyond the blockbusters.</h1><p>Find movies that match your taste, not just what&#39;s popular.</p></div></div>', unsafe_allow_html=True)
    section_heading(1, "Purpose")
    a, b = st.columns(2)
    with a:
        overview_card("▣", "For streaming platforms", "Unlock more value from acquired and licensed movies by connecting overlooked titles with relevant audiences and creating opportunities for viewer retention.")
    with b:
        overview_card("◎", "For viewers", "Spend less time browsing and discover movies that reflect your interests, whether you prefer crowd favorites or something different.")

    section_heading(2, "How recommendations work")
    left, right = st.columns([1, 1], gap="large")
    with left:
        overview_card("▥", "Popularity", "Ranks movies using average ratings and rating counts.", "Baseline model")
        overview_card("◎", "Similar viewers", "Learns from up to 20 viewers using adjusted Pearson correlation.", "Collaborative filtering · KNN")
        overview_card("◇", "Genre matching", "Matches genres you like and dislike using cosine similarity.", "Content-based filtering")
        st.markdown("**Our final approach**")
        st.latex(r"S=\alpha S_{CF}+(1-\alpha)S_{Genre}")
        st.caption("Both scores are normalized to 0–1.")
        st.markdown("**Selected weight: α = 1.0**")
        st.write("Validation favored collaborative filtering. Genre matching and popularity remain fallbacks.")
    with right:
        st.markdown("**From preferences to matches**")
        st.graphviz_chart('''digraph {
          graph [bgcolor="transparent", rankdir=TB, nodesep=.25, ranksep=.45];
          node [shape=box, style="rounded,filled", fontname="Arial", fontsize=11, color="#B99BA2", fillcolor="#F0E6E5", fontcolor="#51313B", margin=".15,.10"];
          edge [color="#A98D94", fontname="Arial", fontsize=9, fontcolor="#62564E"];
          Start [label="Choose your experience", fillcolor="#873247", fontcolor="white"];
          P [label="Popularity"]; C [label="Collaborative filtering", fillcolor="#873247", fontcolor="white"];
          G [label="Genre matching"]; F [label="Eligible movies\\nDiscovery style · Viewing time"];
          M [label="Your movie matches", fillcolor="#873247", fontcolor="white"];
          Start -> P [label="Surprise Me"]; Start -> C [label="Match My Taste"];
          C -> G [label="No peer score"]; G -> P [label="No genre signal"];
          C -> F [label="Score available"]; G -> F [label="Signal available"]; P -> F; F -> M;
        }''')
        st.caption("Eligibility filters restrict the catalog before ranking. Fallbacks can apply to individual movies.")
    st.markdown("**Our data**")
    a,b,c = st.columns(3)
    a.metric("Movies", "9,742"); b.metric("Historical viewers", "610"); c.metric("Ratings", "100,836")
    st.caption("MovieLens latest-small · Known releases: 1902–2018 · Ratings: 1996–2018 · Movie details: TMDb")
    st.markdown("**Discover on your own terms**")
    st.write("Match My Taste uses at least three ratings. Surprise Me needs none. Both let you choose viewing time, number of movies and discovery style.")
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
            st.bar_chart(pd.DataFrame({"Popularity":[77.8,4.2,2.3,1.0],"MovieMatch":[100,68.9,57.2,36.6]}, index=list(descriptions)), color=["#B9AEA5", "#873247"], stack=False, height=280)
            st.write("147 distinct Hidden Gems versus 6 for popularity; precision was 64.3% versus 68.9%.")
            st.caption("Discovery validation, quality threshold 3.5. Coverage measures eligible titles surfaced across users, not actual views.")
        elif finding == "relevance":
            st.markdown("**Performance against the baseline (%)**")
            st.bar_chart(pd.DataFrame({"Popularity":[77.61,10.75],"MovieMatch":[66.74,10.26]}, index=["Precision@5","Recall@5"]), color=["#B9AEA5","#873247"], stack=False, height=280)
            st.write("Popularity performed better overall. Personalized ranking offers broader exposure at some cost to relevance.")
            st.caption("Held-out test ratings. Precision measures relevant picks; recall measures liked titles recovered.")
        else:
            st.markdown("**Selecting the collaborative filtering weight**")
            st.line_chart(pd.DataFrame({"Precision@5 (%)":[56.04,60.66,63.30,65.05,67.91]}, index=pd.Index([0,.25,.5,.75,1],name="CF weight")), color="#873247", height=280)
            st.caption("Validation results across five weights; α = 1 achieved the highest precision.")
    st.caption("Offline results do not establish improvements in actual engagement, revenue or retention.")
    section_heading(4, "Responsible implementation")
    for col, card in zip(st.columns(3), [("▤","Data limitations","Historical ratings end in 2018; popularity bias and changing tastes can affect relevance."),("◇","Defensive design","Input checks, recommendation fallbacks and model-based explanations when Groq fails."),("↗","Model monitoring","Viewer feedback helps identify potential deterioration, but does not prove drift.")]):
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
st.sidebar.caption("MovieLens · Ratings 1996–2018\n\nTMDb · Movie details")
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
