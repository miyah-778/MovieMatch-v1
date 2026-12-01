# 🎬 MovieMatch

**Discover movies that match your taste, or explore something new.**

## 1. The Problem

With thousands of movies available, finding something worth watching can be overwhelming. MovieMatch helps users discover relevant movies based on their preferences or explore well-rated movies without needing any previous ratings.

## 2. Data and Source

MovieMatch uses the **MovieLens latest-small dataset** from [GroupLens](https://grouplens.org/datasets/movielens/latest/), which contains approximately 100,000 ratings across 9,742 movies from 610 users.

The main datasets include:
- `ratings.csv`: Historical user ratings used for collaborative filtering and movie popularity.
- `movie_enriched.csv`: Movie titles, genres, and additional information such as posters, runtimes, and synopses, enriched using TMDb data.

Movie titles are standardized for easier searching and display, while the original movie IDs are preserved.

## 3. Models and Approach

MovieMatch combines several recommendation methods depending on the information available:

- **Popularity baseline:** Recommends generally well-rated movies when users are new to movies or prefer not to provide ratings.
- **Collaborative filtering:** Finds users with similar rating patterns and recommends movies based on their preferences.
- **Genre-based recommendations:** Uses movies that users liked or disliked to identify their genre preferences.
- **Fallback logic:** Uses genre-based or popularity recommendations when there is not enough information for collaborative filtering.

These approaches were chosen to balance personalization with practicality, allowing both new and returning movie viewers to receive recommendations.

Users can also select their discovery level, viewing-time limit, and number of recommendations (1–5). Optional AI-generated explanations help users understand why a movie was recommended.

## 4. How to Run Locally

**Step 1:** Clone the repository.

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
cd YOUR_REPOSITORY
```

**Step 2:** Install the required dependencies.

```bash
pip install -r requirements.txt
```

**Step 3:** Run the Streamlit app.

```bash
streamlit run app.py
```

The app will open in your browser. You can choose to rate at least three movies for personalized recommendations or start without ratings.

AI explanations require a Groq API key configured through Streamlit secrets. If the API is unavailable, MovieMatch provides a general explanation instead.

## 5. Limitations

- **Limited rating history:** The MovieLens dataset is relatively small and may not fully represent current viewing preferences or newer movies.
- **Cold-start problem:** Users with few ratings may receive less personalized recommendations, especially when similar viewers cannot be found.
- **Metadata availability:** Some movies may have missing posters, runtimes, or synopses, which can limit the available recommendations.
- **Historical preferences:** Recommendations are based on past ratings and genres, so they may not always reflect a user's current mood or interests.
- **AI explanations:** Generated explanations may be incomplete or inaccurate and should not be treated as verified facts about a movie.

MovieMatch is intended as a movie discovery tool rather than a guarantee that every recommendation will match a user's taste.
