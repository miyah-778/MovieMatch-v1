
from pathlib import Path
import re
import logging
import pandas as pd
import streamlit as st
from recommender import MovieMatch, DISCOVERY_BANDS, display_title
from groq_helper import explain

# Page setup
st.set_page_config(page_title="MovieMatch", page_icon="🎬", layout="wide", initial_sidebar_state="collapsed")
  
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

div.st-key-mode_personal button, div.st-key-mode_beginner button {min-height: 82px; border-radius: 15px !important; white-space: normal;}
div.st-key-mode_personal button[kind="primary"], div.st-key-mode_beginner button[kind="primary"] {background: #8F3547 !important; border: 2px solid #8F3547 !important;}
div.st-key-mode_personal button[kind="primary"] *, div.st-key-mode_beginner button[kind="primary"] * {color: #FFFFFF !important;}
div.st-key-mode_personal button[kind="secondary"], div.st-key-mode_beginner button[kind="secondary"] {background: #FFFFFF !important; border: 1px solid #DED6CD !important;}
div.st-key-mode_personal button[kind="secondary"] *, div.st-key-mode_beginner button[kind="secondary"] * {color: #292725 !important;}

/* Continue buttons */
div.st-key-continue_step1 button, div.st-key-continue_step2 button {background: #FFFFFF !important; border: 1px solid #DED6CD !important;}
div.st-key-continue_step1 button *, div.st-key-continue_step2 button * {color: #292725 !important;}
div.st-key-continue_step1 button:hover, div.st-key-continue_step2 button:hover {background: #FFFFFF !important; border: 2px solid #8F3547 !important;}
div.st-key-continue_step1 button:hover *, div.st-key-continue_step2 button:hover * {color: #8F3547 !important;}
div.st-key-continue_step1 button:disabled {background: #F0EAE2 !important; opacity: 0.7;}

/* Progress tracker */
.mm-progress {max-width: 340px; margin: 8px 0 26px;}
.mm-progress-header {display: flex; justify-content: space-between; margin-bottom: 9px; font-size: 13px; color: #746D66;}
.mm-progress-header strong {color: #8F3547;}
.mm-bars {display: flex; gap: 5px;}
.mm-bar {height: 5px; flex: 1; border-radius: 8px; background: #E8E1DA;}
.mm-bar.active {background: #8F3547;}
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
    st.error(f"Could not load MovieMatch data: {e}")
    st.stop()

# Session state
# Keep the user's choices and ratings as they move between screens.
defaults = {
    "step": 1, "mode": None, "ratings": {},
    "level": "Under the Radar", "runtime_choice": "No time limit",
    "count": 3, "results": None, "result_mode": "",
    "result_signature": None, "explanations": {}, "show_results": False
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

def select_mode(value):
    if st.session_state.mode != value:
        st.session_state.mode = value
        clear_results()

def next_step():
    st.session_state.step = min(3, st.session_state.step + 1)

def previous_step():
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
    clear_results()

def adjust_preferences():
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


# Header
st.title("🎬 MovieMatch")
st.caption("From crowd favorites to hidden gems, discover movies worth watching.")
with st.expander("About MovieMatch"):
    st.markdown("**Great movies deserve to be discovered.** MovieMatch helps you find movies that match your taste while giving lesser-known titles more visibility.")
    st.markdown("**How it works:** Rate at least 3 movies to match your taste, or explore without ratings. Choose your discovery level, viewing time, and up to 5 recommendations.")
    st.markdown("**Our data:** Built on the MovieLens latest-small dataset, with 100,836 ratings from 610 viewers across 9,742 movies. Movies span 1902 to 2018, with ratings collected between 1996 and 2018. Additional movie details come from TMDb.")
    st.markdown("**When to be careful:** Our data reflects historical viewing preferences and does not include recent releases after 2018. Recommendations may be less reliable for niche tastes or users with few ratings. Some movie details may be missing, and AI explanations are not verified movie facts.")

tab1, tab2 = st.tabs(["🔎 Discover Movies", "🎞️ Your Movie Matches"])

with tab1:

    # Results screen
    if st.session_state.show_results and st.session_state.results is not None and st.session_state.result_signature == current_signature():
        st.header("🎬 Your Movie Matches")
        st.caption(f"{st.session_state.level} · {st.session_state.runtime_choice} · {st.session_state.count} requested · {st.session_state.result_mode}")

        if not st.session_state.results:
            st.warning("No movies match your settings. Try another discovery level or a longer viewing time.")
        else:
            st.caption(f"Found {len(st.session_state.results)} movie(s) for you.")

            if len(st.session_state.results) < st.session_state.count:
                st.info(f"We found {len(st.session_state.results)} of {st.session_state.count} requested movies.")

            for i, movie in enumerate(st.session_state.results, 1):
                st.markdown(f"### {i}. {result_title(movie)}")
                st.caption(f"{str(movie.get('genres', '')).replace('|', ' · ')} · {format_runtime(movie.get('runtime'))}")
                st.caption(recommendation_label(movie.get("recommendation_source", "")))

            st.caption("See posters, descriptions, and explanations in Your Movie Matches above.")

        st.write("")
        left, _ = st.columns([1, 3])
        with left:
            st.button("← Adjust My Preferences", key="adjust_preferences", on_click=adjust_preferences, use_container_width=True)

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
                st.button("Match My Taste", key="mode_personal", type="primary" if st.session_state.mode == "personal" else "secondary", on_click=select_mode, args=("personal",), use_container_width=True)
                st.caption("Rate movies you've watched")
            with b:
                st.button("Surprise Me", key="mode_beginner", type="primary" if st.session_state.mode == "beginner" else "secondary", on_click=select_mode, args=("beginner",), use_container_width=True)
                st.caption("Explore without ratings")

            st.write("")
            nav, _ = st.columns([1, 3])
            with nav:
                st.button("Continue →", key="continue_step1", disabled=st.session_state.mode is None, on_click=next_step, use_container_width=True)

        # Step 2: Discovery preferences
        elif step == 2:
            st.subheader("What are you in the mood for?")
            st.caption("From familiar favorites to unexpected finds.")
            descriptions = {
                "Popular Picks": "Well-loved movies with broad appeal.",
                "Under the Radar": "Good movies you might have missed.",
                "Hidden Gems": "Lesser-known movies worth discovering.",
                "Deep Cuts": "Niche picks for curious viewers."
            }
            st.markdown("**Discovery style**")
            if "level_selector" not in st.session_state:
                st.session_state.level_selector = st.session_state.level
            st.selectbox("Discovery style", list(DISCOVERY_BANDS), key="level_selector", on_change=update_level, label_visibility="collapsed")
            st.caption(descriptions[st.session_state.level])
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
            back, forward, _ = st.columns([1, 1, 3])
            with back:
                st.button("← Back", on_click=previous_step, use_container_width=True)
            with forward:
                st.button("Continue →", key="continue_step2", on_click=next_step, use_container_width=True)

        # Step 3: Ratings and settings
        else:
            if st.session_state.mode == "personal":
                st.subheader("Tell us what you've watched")
                st.caption("Rate at least 3 movies to personalize your matches. Try including movies you liked and disliked (optional).")
                query = st.text_input("Search a movie you've watched", placeholder="Search by title, e.g. The Matrix", key="movie_search_query").strip()
                # Search both the cleaned and original titles, without treating input as regex.
                if len(query) >= 2:
                    matches = catalog[(catalog["display_title"].str.contains(query, case=False, regex=False, na=False) | catalog["title"].fillna("").str.contains(query, case=False, regex=False, na=False))].sort_values("display_title").head(15)
                    if matches.empty:
                        st.info("No matching movie found. Try fewer words or another spelling.")
                    else:
                        ids = matches["movieId"].astype(int).tolist()
                        selected = st.selectbox("Movie", ids, format_func=lambda mid: movie_titles[mid], key=f"search_{query.lower()}")
                        rating = st.selectbox("Your rating", [None] + [x/2 for x in range(10, 0, -1)], format_func=lambda x: "Choose a rating" if x is None else f"{x:g} ★", key="search_rating")
                        if st.button("Add rating", key="add_search", disabled=rating is None):
                            add_search_rating(selected, rating)
                            st.success(f"Added {movie_titles[selected]} — {rating:g} ★")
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
                            poster = movie.get("poster_url")
                            if isinstance(poster, str) and poster.startswith("https://"):
                                st.image(poster, use_container_width=True)
                            else:
                                st.caption("🎞️ Poster unavailable")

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
                st.progress(min(count_rated / 3, 1.0))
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

            # Compact preference summary
            st.markdown("**Your movie night**")
            viewing = "Any length" if st.session_state.runtime_choice == "No time limit" else st.session_state.runtime_choice
            st.write(f"{st.session_state.level} · {viewing} · {st.session_state.count} {'movie' if st.session_state.count == 1 else 'movies'}")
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
                        st.rerun()
                    except Exception as e:
                        clear_results()
                        logging.exception("MovieMatch recommendation failure")
                        st.error("We couldn't generate your matches right now. Try a different discovery level or a longer viewing time, then try again. If the problem continues, refresh the app.")

# Tab 2: Detailed recommendations
with tab2:
    if st.session_state.results is None or st.session_state.result_signature != current_signature():
        st.info("Finish the steps in Discover Movies to see your recommendations here.")

    elif not st.session_state.results:
        st.warning("No matches yet. Return to Discover Movies to adjust your preferences.")

    else:
        st.subheader("Your Movie Matches")
        st.caption(st.session_state.result_mode)

        # The API key is optional; recommendations still work without AI explanations.
        try:
            api_key = st.secrets.get("GROQ_API_KEY")
        except Exception:
            api_key = None

        liked = []
        if st.session_state.mode == "personal":
            liked = [str(model.metadata.loc[mid, "clean_title"]) for mid, r in st.session_state.ratings.items() if r >= 3.5 and mid in model.metadata.index]

        for i, movie in enumerate(st.session_state.results, 1):
            st.divider()
            left, right = st.columns([1, 3], gap="large")

            with left:
                poster = movie.get("poster_url")
                if isinstance(poster, str) and poster.startswith("https://"):
                    st.image(poster, use_container_width=True)
                else:
                    st.caption("🎞️ Poster unavailable")

            with right:
                st.subheader(f"{i}. {result_title(movie)}")
                st.caption(f"{str(movie.get('genres', '')).replace('|', ' · ')} · {format_runtime(movie.get('runtime'))}")

                source = movie.get("recommendation_source", "")
                st.caption(recommendation_label(source))

                overview = movie.get("overview")
                st.write(overview if isinstance(overview, str) and overview.strip() else "Synopsis unavailable.")

                mid = int(movie["movieId"])
                # Request explanations only when asked, then keep them for later reruns.
                if st.button("✨ Why this movie?", key=f"explain_{mid}"):
                    try:
                        with st.spinner("Preparing your explanation..."):
                            explanation, ai = explain(movie, liked if source != "Popularity baseline" else [], api_key)
                        st.session_state.explanations[mid] = (explanation, ai)
                    except Exception:
                        logging.exception("MovieMatch explanation failure")
                        st.session_state.explanations[mid] = ("An explanation isn't available right now. You can still explore the movie details or try again later.", False)

                if mid in st.session_state.explanations:
                    explanation, ai = st.session_state.explanations[mid]
                    st.write(explanation)
                    if not ai:
                        st.caption("AI explanation unavailable. Showing a general explanation instead.")

        st.caption("Want different picks? Return to Discover Movies and adjust your settings.")
