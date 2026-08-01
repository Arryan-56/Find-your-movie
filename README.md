# Movie Recommender System

A movie recommendation engine built on the MovieLens dataset, implementing two
classic collaborative filtering approaches — **item-based collaborative
filtering** and **SVD matrix factorization** — with a Streamlit demo app for
interactive testing.

## Problem

Given a user's past ratings, predict which movies they're likely to enjoy next.
This is a core recommender systems problem tackled two ways here:

1. **"Movies like this movie"** — item-based CF, using rating patterns to find
   movies similar to one the user already likes.
2. **"Movies this user will like"** — SVD matrix factorization, learning latent
   taste factors from the full user-item ratings matrix to predict ratings for
   unseen movies.

## Dataset

[MovieLens ml-latest-small](https://grouplens.org/datasets/movielens/)

- 610 users
- 9,724 movies
- 100,836 ratings (scale: 0.5–5.0)
- Sparsity: 98.3%

## Approach

### 1. Exploratory Data Analysis (`eda.py`)
- Rating distribution, sparsity, missing values, duplicates
- Ratings-per-user and ratings-per-movie distributions (long-tail check)
- Genre breakdown
- Builds and saves the user-item ratings matrix

### 2. Item-Based Collaborative Filtering (`collaborative.py`)
- Computes cosine similarity between movies based on user rating patterns
- `get_similar_movies(title, n)` — returns top-N movies similar to a given title
- `recommend_for_user(user_id, n, min_ratings=20)` — weighted recommendations
  based on a user's rating history
- **Cold-start fix:** candidate movies must have ≥20 ratings in the dataset,
  otherwise similarity scores are unreliable (a movie with 1–2 raters can
  trivially show similarity of 1.0 to other rarely-rated movies)

### 3. SVD Matrix Factorization (`svd_model.py`)
- Trained using the `surprise` library's SVD implementation
- 80/20 train/test split (`random_state=42`)
- Learns latent factors for users and movies to predict ratings directly
- `get_top_n_recommendations(user_id, n)` — top-N predicted-rating recommendations

### 4. Evaluation (`evaluate.py`)
- Compares both models on the same held-out test users
- Metrics: RMSE, MAE (SVD only, since item-based CF doesn't predict exact
  ratings the same way), and Precision@K / Recall@K (both models, k=5 and k=10)
- "Relevant" = rating ≥ 4.0 in the test set

### 5. Streamlit Demo (`app.py`)
- Interactive UI to switch between Item-Based CF and SVD
- Pick a movie → see similar movies (CF), or pick a user ID → see personalized
  predictions (SVD)
- Same cold-start filtering applied so results are always trustworthy

## Results

| Model         | RMSE   | MAE    | P@5    | R@5    | P@10   | R@10   |
|---------------|--------|--------|--------|--------|--------|--------|
| Item-Based CF | –      | –      | 0.0340 | 0.0130 | 0.0260 | 0.0191 |
| SVD           | 0.8807 | 0.6766 | 0.0500 | 0.0120 | 0.0380 | 0.0178 |

**Key findings:**
- SVD outperforms item-based CF on precision at both k=5 and k=10, meaning a
  higher share of its top recommendations match movies users actually rated
  highly.
- Recall is comparable between the two models.
- This matches expectations: with 98.3% sparsity, matrix factorization
  generalizes better than neighborhood-based CF, since it learns latent taste
  factors rather than relying on direct co-rating overlap between items.
- Precision/recall values in the 0.02–0.05 range are consistent with published
  benchmarks on this dataset size — top-N evaluation is a strict test, since
  most users only have a handful of "liked" movies in their held-out test slice.
- The two models surface qualitatively different recommendations: item-based CF
  leans toward popular mainstream titles, while SVD picked up on more nuanced
  taste patterns (e.g. classic/arthouse films for certain users), showing the
  value of latent-factor models for personalization.

## How to Run

```bash
# Install dependencies
pip install pandas numpy matplotlib seaborn scikit-surprise streamlit

# Place MovieLens ml-latest-small files in data/ratings.csv and data/movies.csv

# Run pipeline in order
python eda.py
python collaborative.py
python svd_model.py
python evaluate.py

# Launch interactive demo
streamlit run app.py
```

## Project Structure

```
movie-recommender/
├── data/
│   ├── ratings.csv
│   └── movies.csv
├── eda.py
├── collaborative.py
├── svd_model.py
├── evaluate.py
├── app.py
├── user_item_matrix.pkl      # generated
├── item_similarity.pkl       # generated
├── svd_model.pkl             # generated
├── eda_overview.png          # generated
└── README.md
```

## Tech Stack

Python, pandas, numpy, scikit-learn, scikit-surprise, matplotlib, seaborn,
Streamlit

## Future Improvements

- Hybrid model combining item-based CF and SVD scores
- Content-based filtering using genre/metadata for true cold-start movies
- Hyperparameter tuning for SVD (grid search on `n_factors`, `lr_all`, `reg_all`)
- Deploy the Streamlit app (Streamlit Community Cloud) for a live demo link
