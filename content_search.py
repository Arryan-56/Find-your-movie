"""
content_search.py
Smart free-text movie search: builds a candidate pool from TMDB (Discover +
Keyword search), then ranks candidates by TF-IDF cosine similarity between
the user's query and each movie's title + overview text.

Depends on api_client.py (must be in the same folder).
"""

import requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from api_client import (
    TMDB_API_KEY,
    TMDB_BASE_URL,
    discover_movies,
    search_movies,
)


# -------------------------------
# Keyword lookup (TMDB tags things like "jungle", "time travel", "superhero" as keywords)
# -------------------------------
STOPWORDS = {
    "a", "an", "the", "movie", "movies", "film", "films", "about", "with",
    "where", "who", "that", "set", "story", "and", "or", "of", "in", "on",
    "someone", "person", "like", "want", "see", "good", "great",
}


def search_keyword_ids(query, max_keywords_per_word=2, max_total=8):
    """
    Searches TMDB's keyword database word-by-word (not as one literal phrase),
    since TMDB keyword tags are usually single concepts (e.g. 'jungle',
    'time travel', 'heist'). A multi-word phrase rarely matches directly.
    Returns a deduplicated list of keyword IDs across all meaningful words.
    """
    words = [w.strip(".,!?").lower() for w in query.split()]
    words = [w for w in words if w and w not in STOPWORDS]

    keyword_ids = []
    seen = set()

    for word in words:
        url = f"{TMDB_BASE_URL}/search/keyword"
        params = {"api_key": TMDB_API_KEY, "query": word}

        try:
            resp = requests.get(url, params=params, timeout=10)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"Error searching keyword '{word}': {e}")
            continue

        results = resp.json().get("results", [])
        for k in results[:max_keywords_per_word]:
            if k["id"] not in seen:
                seen.add(k["id"])
                keyword_ids.append(k["id"])

        if len(keyword_ids) >= max_total:
            break

    return keyword_ids[:max_total]


def discover_by_keywords(keyword_ids, genre_id=None, min_rating=None,
                          start_date=None, end_date=None, pages=2):
    """Fetch movies tagged with any of the given keyword IDs, across a few pages."""
    if not keyword_ids:
        return []

    url = f"{TMDB_BASE_URL}/discover/movie"
    all_results = []

    for page in range(1, pages + 1):
        params = {
            "api_key": TMDB_API_KEY,
            "language": "en-US",
            "with_keywords": "|".join(str(k) for k in keyword_ids),  # OR logic
            "vote_count.gte": 20,
            "page": page,
        }
        if genre_id:
            params["with_genres"] = genre_id
        if min_rating:
            params["vote_average.gte"] = min_rating
        if start_date:
            params["primary_release_date.gte"] = start_date
        if end_date:
            params["primary_release_date.lte"] = end_date

        try:
            resp = requests.get(url, params=params, timeout=10)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"Error in discover_by_keywords: {e}")
            break

        results = resp.json().get("results", [])
        if not results:
            break
        all_results.extend(results)

    return all_results


# -------------------------------
# Build a candidate pool combining plain Discover + keyword-based Discover
# -------------------------------
def build_candidate_pool(query=None, genre_id=None, min_rating=None,
                          start_date=None, end_date=None, discover_pages=3):
    """
    Combines:
    1. Plain Discover results (genre/rating/date filters only)
    2. Keyword-matched Discover results (if query given)
    Deduplicates by movie id.
    """
    candidates = {}

    # Plain discover, a few pages for a bigger pool
    for page in range(1, discover_pages + 1):
        page_results = discover_movies(
            genre_id=genre_id, min_rating=min_rating,
            start_date=start_date, end_date=end_date, page=page
        )
        if not page_results:
            break
        for m in page_results:
            candidates[m["id"]] = m

    # Keyword-based discover, if there's a free-text query
    if query:
        keyword_ids = search_keyword_ids(query)
        keyword_results = discover_by_keywords(
            keyword_ids, genre_id=genre_id, min_rating=min_rating,
            start_date=start_date, end_date=end_date
        )
        for m in keyword_results:
            candidates[m["id"]] = m

        # Also include direct title/text search results (catches actor names,
        # character names, and titles the keyword search won't cover)
        text_search_results = search_movies(query)
        for m in text_search_results:
            candidates[m["id"]] = m

    return list(candidates.values())


# -------------------------------
# Rank candidates by TF-IDF similarity to the free-text query
# -------------------------------
def rank_by_text_similarity(candidates, query, top_n=10):
    """
    Ranks a list of TMDB movie dicts by how well their title+overview
    matches the free-text query, using TF-IDF + cosine similarity.
    """
    if not candidates or not query:
        return candidates[:top_n]

    texts = [f"{m.get('title', '')} {m.get('overview', '')}" for m in candidates]
    texts.append(query)  # query goes last

    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf_matrix = vectorizer.fit_transform(texts)

    query_vec = tfidf_matrix[-1]
    movie_vecs = tfidf_matrix[:-1]

    similarities = cosine_similarity(query_vec, movie_vecs).flatten()

    for m, score in zip(candidates, similarities):
        m["text_similarity"] = float(score)

    ranked = sorted(candidates, key=lambda m: m["text_similarity"], reverse=True)
    return ranked[:top_n]


# -------------------------------
# Main entry point: mood + filters + optional free text -> ranked results
# -------------------------------
def smart_search(genre_id=None, min_rating=None, start_date=None, end_date=None,
                  query=None, top_n=10):
    """
    Full pipeline: build candidate pool from filters (+ keywords if query given),
    then rank by text similarity if a query was provided, else just return
    the highest-rated candidates.
    """
    candidates = build_candidate_pool(
        query=query, genre_id=genre_id, min_rating=min_rating,
        start_date=start_date, end_date=end_date
    )

    if not candidates:
        return []

    if query:
        return rank_by_text_similarity(candidates, query, top_n=top_n)
    else:
        # no text query -> just sort by rating
        ranked = sorted(candidates, key=lambda m: m.get("vote_average", 0), reverse=True)
        return ranked[:top_n]


# -------------------------------
# Demo
# -------------------------------
if __name__ == "__main__":
    print("=== Smart search: 'jungle setting', Action, rating >= 6.5 ===\n")
    from api_client import get_genre_map

    genres = get_genre_map()
    action_id = genres.get("Action")

    results = smart_search(
        genre_id=action_id,
        min_rating=6.5,
        query="jungle setting survival",
        top_n=5,
    )

    for m in results:
        print(f"- {m['title']} ({m.get('release_date', 'N/A')[:4]})  "
              f"[TMDB: {m.get('vote_average')}]  "
              f"(text match score: {m.get('text_similarity', 0):.3f})")
        print(f"    {m.get('overview', '')[:120]}...")
        print()
