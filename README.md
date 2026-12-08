# 🎬 MovieMatch

**Beyond the blockbusters.** Find movies that match your taste, not just what's popular.

## 1. Business problem

Popularity-driven recommendations can leave much of a streaming platform's licensed catalog undiscovered while making it harder for viewers to find movies that reflect their individual interests.

MovieMatch helps platforms make better use of existing content and gives viewers more control over what they discover. Broader exposure could support engagement and retention, although these business outcomes have not yet been tested.

## 2. How to use MovieMatch

- **Overview:** Explore the business purpose, recommendation methods, evaluation results and limitations.
- **Discover Movies:** Choose Match My Taste (rate at least three movies, ideally including liked and disliked titles) or Surprise Me (no ratings required). Both modes let you set a viewing-time limit, request 1–5 movies and choose a discovery style.
- **Model Monitoring:** Review viewer feedback, adjust the satisfaction benchmark, filter by recommendation mode and explore detailed analytics.

| Discovery style | Historical ratings per movie | Share of 610 viewers who rated it |
|---|---:|---:|
| Popular Picks | 150+ | 24.6%+ |
| Under the Radar | 50–149 | 8.2–24.4% |
| Hidden Gems | 25–49 | 4.1–8.0% |
| Deep Cuts | 10–24 | 1.6–3.9% |

These percentages describe MovieLens rating participation, not actual viewership. Discovery categories are based on rating counts, with a minimum average-rating quality threshold of 3.5.

## 3. Data and sources

| Dataset | Details |
|---|---|
| Movie catalog | 9,742 movies; known release years 1902–2018 |
| Historical viewers | 610 |
| Ratings | 100,836; collected 1996–2018; scale 0.5–5 |
| Movie metadata | Titles, genres, runtimes, descriptions and poster URLs where available |

The ratings and original catalog come from [MovieLens latest-small](https://grouplens.org/datasets/movielens/latest/). Additional movie details come from [TMDb](https://www.themoviedb.org/). The app uses historical ratings, not a live streaming catalog.

## 4. Recommendation approach

| Method | How it works |
|---|---|
| Popularity (baseline) | Uses a weighted average that shrinks movie ratings toward the overall mean when few ratings are available. |
| Collaborative filtering (KNN) | Finds up to 20 similar viewers using adjusted Pearson correlation and predicts preferences from their ratings. |
| Genre matching | Builds a preference profile from liked and disliked genres and compares movies using cosine similarity. |

We tested five weights for combining normalized collaborative-filtering and genre scores:

`Score = alpha * CF_score + (1 - alpha) * Genre_score`

Validation selected **alpha = 1.0**, which achieved the highest Precision@5 among the tested weights. Collaborative filtering is therefore preferred when available; genre matching and popularity provide fallbacks. Surprise Me uses popularity within the selected discovery category. Viewing-time and discovery filters restrict eligible movies before the final ranking.

Groq generates short recommendation explanations from available movie details and preference context. It does not determine the rankings. If the API is unavailable, the app provides a model-based explanation instead.

## 5. Performance and business value

### Overall held-out test results

| Metric | Popularity | MovieMatch |
|---|---:|---:|
| Precision@5 | 77.61% | 66.74% |
| Recall@5 | 10.75% | 10.26% |

Precision measures the share of recommended movies that were relevant in the rated-item evaluation; recall measures the share of relevant held-out movies recovered. Popularity performed better overall, particularly on precision.

### Catalog coverage by discovery style

| Discovery style | Popularity | MovieMatch |
|---|---:|---:|
| Popular Picks | 77.8% | 100.0% |
| Under the Radar | 4.2% | 68.9% |
| Hidden Gems | 2.3% | 57.2% |
| Deep Cuts | 1.0% | 36.6% |

In a separate discovery validation experiment (quality threshold 3.5), MovieMatch surfaced 147 distinct Hidden Gems compared with 6 for popularity, or 24.5 times as many. Hidden Gems Precision@5 was 64.3% versus 68.9% for the baseline.

The trade-off is broader catalog exposure at the cost of some recommendation relevance. Coverage measures distinct eligible titles recommended across users, not actual views, revenue or retention. The relevance and coverage experiments use different evaluation protocols and should not be treated as interchangeable.

## 6. Feedback and model monitoring

Viewers can optionally report how many recommended movies they had already watched, their overall satisfaction (1–5), and either taste match or discovery interest depending on their mode. All three answers are required to submit feedback.

The dashboard tracks satisfaction, response counts and previously watched share. Staff can filter all metrics and charts by recommendation mode and export the selected feedback as CSV. The default satisfaction target is 4/5. Below-target feedback with fewer than 30 responses is marked insufficient; with at least 30 responses, it prompts a model review. Above-target feedback with a small sample is still flagged as limited evidence.

The dashboard supports investigation, not automatic retraining. Low satisfaction alone does not establish data drift.

## 7. Run locally

Clone or download the repository, then open a terminal in its root directory.

```bash
python -m pip install -r requirements.txt
python -m pip install requests
python -m streamlit run app_v3.py
```

Use a recent Streamlit version that supports the widgets and chart options used in V3.4. The expected files are:

```text
app_v3.py
recommender.py
groq_helper.py
requirements.txt
data/
    ratings.csv
    movie_enriched.csv
```

The recommender also supports `data/movies.csv` as a basic catalog fallback if enriched metadata is unavailable.

For optional AI explanations, create `.streamlit/secrets.toml` locally:

```toml
GROQ_API_KEY = "your_groq_api_key"
```

Get a key from [Groq](https://console.groq.com/keys). Never commit secrets to GitHub. On Streamlit Community Cloud, enter the key in the deployment's Secrets settings and select `app_v3.py` as the main file.

The app creates `feedback_v2.sqlite3` automatically. No database setup is required for the prototype.

## 8. Limitations and next steps

- **Historical data and bias:** Ratings end in 2018 and may not reflect current tastes. Popularity bias and sparse ratings can limit recommendations for niche interests.
- **Limited preference information:** Three ratings may not identify reliable peers or genre preferences. Fallbacks keep the app useful but may be less personalized.
- **Incomplete metadata:** Some posters, descriptions or runtimes may be unavailable. AI explanations can also be inaccurate.
- **Business trade-off:** Greater catalog exposure does not guarantee viewers will enjoy or watch the recommended movies. Live experiments are needed to measure engagement and retention.
- **Privacy and storage:** The app does not ask for names or contact details, but recommendation IDs and feedback are stored. The monitoring dashboard and CSV export are public. Local SQLite storage may be lost on redeployment; export backups regularly.

For production, refresh the catalog and ratings, connect persistent storage, restrict staff access, collect movie-level feedback and monitor performance over time. Test model changes against the baseline before deploying them.

## Project team

Miya Hu · Leon Pan · Paula Liao
