"""
api_client.py
Wraps TMDB (Discover + Search + Genres) and OMDb (real IMDb ratings) APIs
for the Mood-Based Movie Finder.

Requires a .env file in the same folder with:
    TMDB_API_KEY=your_key_here
    OMDB_API_KEY=your_key_here
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

TMDB_API_KEY = os.getenv("TMDB_API_KEY")
OMDB_API_KEY = os.getenv("OMDB_API_KEY")

TMDB_BASE_URL = "https://api.themoviedb.org/3"
OMDB_BASE_URL = "http://www.omdbapi.com/"

if not TMDB_API_KEY:
    raise ValueError("TMDB_API_KEY not found. Check your .env file.")
if not OMDB_API_KEY:
    raise ValueError("OMDB_API_KEY not found. Check your .env file.")


# -------------------------------
# Genre list (id <-> name mapping)
# -------------------------------
def get_genre_map():
    """
    Returns a dict {genre_name: genre_id} for movie genres.
    Used since TMDB's Discover endpoint filters by genre ID, not name.
    """
    url = f"{TMDB_BASE_URL}/genre/movie/list"
    params = {"api_key": TMDB_API_KEY, "language": "en-US"}

    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"Error fetching genres: {e}")
        return {}

    data = resp.json()
    return {g["name"]: g["id"] for g in data.get("genres", [])}


# -------------------------------
# Full movie details for a detail view: overview, real IMDb rating, and
# real "where to watch" data (TMDB's watch/providers, powered by JustWatch)
# -------------------------------
def get_movie_full_details(tmdb_id, region="US"):
    """
    Single TMDB call (with append_to_response) to get overview, poster,
    external IMDb id, and watch providers, then one OMDb call for the real
    IMDb rating. Returns a flat dict ready for the frontend.
    """
    url = f"{TMDB_BASE_URL}/movie/{tmdb_id}"
    params = {
        "api_key": TMDB_API_KEY,
        "language": "en-US",
        "append_to_response": "external_ids,watch/providers",
    }

    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"Error fetching movie details for {tmdb_id}: {e}")
        return None

    data = resp.json()

    imdb_id = data.get("external_ids", {}).get("imdb_id")
    imdb_rating = get_imdb_rating(imdb_id)

    providers_by_region = data.get("watch/providers", {}).get("results", {})
    region_data = providers_by_region.get(region, {})

    def provider_names(key):
        return [p["provider_name"] for p in region_data.get(key, [])]

    # Prefer subscription streaming, fall back to rent/buy if not streaming anywhere
    where_to_watch = provider_names("flatrate")
    if not where_to_watch:
        where_to_watch = provider_names("rent") or provider_names("buy")

    poster_path = data.get("poster_path")

    return {
        "id": tmdb_id,
        "title": data.get("title", "Unknown"),
        "year": (data.get("release_date") or "")[:4],
        "tmdb_rating": data.get("vote_average"),
        "imdb_rating": imdb_rating or "N/A",
        "overview": data.get("overview", "No overview available."),
        "poster": f"https://image.tmdb.org/t/p/w500{poster_path}" if poster_path else None,
        "where_to_watch": where_to_watch,
    }


# -------------------------------
# Popular movies right now (for decorative carousel / homepage)
# -------------------------------
def get_popular_movies(page=1):
    """Returns TMDB's currently trending/popular movies list."""
    url = f"{TMDB_BASE_URL}/movie/popular"
    params = {"api_key": TMDB_API_KEY, "language": "en-US", "page": page}

    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"Error fetching popular movies: {e}")
        return []

    return resp.json().get("results", [])


# -------------------------------
# Discover: filter by genre, rating, date range
# -------------------------------
def discover_movies(genre_id=None, min_rating=None, start_date=None, end_date=None,
                     min_vote_count=50, page=1):
    """
    Query TMDB's Discover endpoint.

    genre_id: int, TMDB genre ID
    min_rating: float, minimum vote_average (e.g. 7.0)
    start_date / end_date: str, "YYYY-MM-DD"
    min_vote_count: int, filters out movies with too few votes (avoids
                     obscure movies with a single 10/10 rating skewing results)
    """
    url = f"{TMDB_BASE_URL}/discover/movie"
    params = {
        "api_key": TMDB_API_KEY,
        "language": "en-US",
        "sort_by": "vote_average.desc",
        "vote_count.gte": min_vote_count,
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
        print(f"Error in discover_movies: {e}")
        return []

    return resp.json().get("results", [])


# -------------------------------
# Search: free-text query (title-based)
# -------------------------------
def search_movies(query, page=1):
    """
    Query TMDB's Search endpoint with free text.
    Good for title matches and reasonably good for well-known plot/character
    terms, but NOT a full semantic search over plot descriptions.
    """
    url = f"{TMDB_BASE_URL}/search/movie"
    params = {
        "api_key": TMDB_API_KEY,
        "language": "en-US",
        "query": query,
        "page": page,
    }

    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"Error in search_movies: {e}")
        return []

    return resp.json().get("results", [])


# -------------------------------
# Get external IDs (needed to fetch imdb_id for OMDb lookup)
# -------------------------------
def get_imdb_id(tmdb_movie_id):
    """Given a TMDB movie ID, returns its IMDb ID (e.g. 'tt0111161')."""
    url = f"{TMDB_BASE_URL}/movie/{tmdb_movie_id}/external_ids"
    params = {"api_key": TMDB_API_KEY}

    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"Error fetching imdb_id for TMDB id {tmdb_movie_id}: {e}")
        return None

    return resp.json().get("imdb_id")


# -------------------------------
# OMDb: real IMDb rating lookup
# -------------------------------
def get_imdb_rating(imdb_id):
    """Given an IMDb ID, returns the real IMDb rating as a string (e.g. '9.3') or None."""
    if not imdb_id:
        return None

    params = {"apikey": OMDB_API_KEY, "i": imdb_id}

    try:
        resp = requests.get(OMDB_BASE_URL, params=params, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"Error fetching OMDb rating for {imdb_id}: {e}")
        return None

    data = resp.json()
    if data.get("Response") == "False":
        return None

    return data.get("imdbRating")


# -------------------------------
# Convenience: enrich a TMDB movie result with real IMDb rating
# -------------------------------
def enrich_with_imdb_rating(tmdb_movie):
    """
    Takes a single TMDB movie dict (from discover/search results) and adds
    an 'imdb_rating' key by looking up its imdb_id via OMDb.
    """
    imdb_id = get_imdb_id(tmdb_movie["id"])
    imdb_rating = get_imdb_rating(imdb_id)
    tmdb_movie["imdb_id"] = imdb_id
    tmdb_movie["imdb_rating"] = imdb_rating
    return tmdb_movie


# -------------------------------
# Demo
# -------------------------------
if __name__ == "__main__":
    print("Fetching genre list...")
    genres = get_genre_map()
    print(f"Found {len(genres)} genres.")
    print("Sample genres:", dict(list(genres.items())[:5]))

    action_id = genres.get("Action")
    print(f"\nDiscover: Action movies, rating >= 7.0, 2020-2024 (genre_id={action_id})")
    results = discover_movies(
        genre_id=action_id,
        min_rating=7.0,
        start_date="2020-01-01",
        end_date="2024-12-31",
    )

    print(f"Got {len(results)} results. Showing top 5 with real IMDb ratings:\n")
    for movie in results[:5]:
        enriched = enrich_with_imdb_rating(movie)
        print(f"- {enriched['title']} ({enriched.get('release_date', 'N/A')[:4]})")
        print(f"    TMDB rating: {enriched['vote_average']}  |  IMDb rating: {enriched.get('imdb_rating', 'N/A')}")
        print(f"    Overview: {enriched['overview'][:120]}...")
        print()
