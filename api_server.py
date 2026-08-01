"""
api_server.py
Small local Flask API that exposes your real search logic (api_client.py +
content_search.py) to the SceneThat-style frontend running inside app.py.

Run this in its OWN terminal, separate from `streamlit run app.py`:
    python api_server.py

It starts on http://localhost:5001
"""

from concurrent.futures import ThreadPoolExecutor

from flask import Flask, request, jsonify
from flask_cors import CORS

from api_client import get_genre_map, enrich_with_imdb_rating, get_popular_movies, get_movie_full_details
from content_search import smart_search

app = Flask(__name__)
CORS(app)  # allows the Streamlit-embedded frontend (different origin) to call this API

# Cache the genre map once at startup (rarely changes)
GENRE_MAP = get_genre_map()


@app.route("/api/genres", methods=["GET"])
def genres():
    """Returns { genre_name: genre_id } for all movie genres."""
    return jsonify(GENRE_MAP)


@app.route("/api/popular", methods=["GET"])
def popular():
    """Returns currently popular movies (real TMDB data), for decorative use."""
    movies = get_popular_movies()
    results = []
    for m in movies[:12]:
        poster_path = m.get("poster_path")
        results.append({
            "id": m.get("id"),
            "title": m.get("title", "Unknown"),
            "year": (m.get("release_date") or "")[:4],
            "rating": m.get("vote_average"),
            "image": f"https://image.tmdb.org/t/p/w500{poster_path}" if poster_path else None,
        })
    return jsonify({"results": results})


@app.route("/api/movie/<int:movie_id>", methods=["GET"])
def movie_details(movie_id):
    """
    Full detail view for a single movie: overview, real IMDb rating, and
    real 'where to watch' streaming/rental availability (TMDB watch
    providers, powered by JustWatch). Used for the simple detail popup -
    no chat, just plot + rating + where to watch.
    """
    details = get_movie_full_details(movie_id)
    if not details:
        return jsonify({"error": "Movie not found"}), 404
    return jsonify(details)


@app.route("/api/search", methods=["GET"])
def search():
    """
    Real search endpoint. Query params:
      q          - free-text description (optional)
      genre      - genre name, must match a key from /api/genres (optional)
      min_rating - minimum IMDb rating, float (optional, default 0)
      start_year - int (optional)
      end_year   - int (optional)
      n          - number of results to return (optional, default 6)
    """
    query = request.args.get("q", "").strip() or None
    genre_name = request.args.get("genre", "").strip()
    min_rating = float(request.args.get("min_rating", 0) or 0)
    start_year = request.args.get("start_year")
    end_year = request.args.get("end_year")
    n_results = int(request.args.get("n", 6))

    genre_id = GENRE_MAP.get(genre_name) if genre_name and genre_name != "Any" else None
    start_date = f"{start_year}-01-01" if start_year else None
    end_date = f"{end_year}-12-31" if end_year else None

    # Pull a wider pool since some results get dropped after real IMDb filtering
    candidates = smart_search(
        genre_id=genre_id,
        min_rating=None,  # filtered by real IMDb rating below instead
        start_date=start_date,
        end_date=end_date,
        query=query,
        top_n=max(n_results * 3, 15),
    )

    if not candidates:
        return jsonify({"results": [], "count": 0})

    # Candidates are already ranked (by text relevance/quality/popularity, or
    # by TMDB rating). Only enrich a capped shortlist with real IMDb data -
    # each enrichment is 2 network calls, so enriching all ~45 candidates was
    # the main cause of slow searches. This keeps it fast while still giving
    # the IMDb-based filter/sort below enough options to work with.
    ENRICH_POOL_SIZE = min(len(candidates), max(n_results * 2, 12))
    shortlist = candidates[:ENRICH_POOL_SIZE]

    # Run IMDb lookups in parallel instead of one-by-one (I/O-bound requests
    # benefit heavily from concurrency here)
    with ThreadPoolExecutor(max_workers=8) as executor:
        enriched = list(executor.map(enrich_with_imdb_rating, shortlist))

    def imdb_value(m):
        try:
            return float(m.get("imdb_rating") or 0)
        except (ValueError, TypeError):
            return 0.0

    filtered = [m for m in enriched if m.get("imdb_rating") and imdb_value(m) >= min_rating]
    final = filtered if filtered else enriched
    final.sort(key=imdb_value, reverse=True)
    final = final[:n_results]

    # Shape the response to match exactly what the frontend expects
    results = []
    for m in final:
        year = (m.get("release_date") or "")[:4]
        poster_path = m.get("poster_path")
        results.append({
            "id": m.get("id"),
            "title": m.get("title", "Unknown"),
            "year": year,
            "rating": m.get("vote_average"),
            "imdbRating": m.get("imdb_rating") or "N/A",
            "genres": [],  # TMDB search results don't include genre names directly, only IDs
            "poster": f"https://image.tmdb.org/t/p/w500{poster_path}" if poster_path else None,
            "overview": m.get("overview", "No overview available."),
        })

    return jsonify({"results": results, "count": len(results)})


if __name__ == "__main__":
    print(f"Loaded {len(GENRE_MAP)} genres.")
    print("Starting API server on http://localhost:5001 ...")
    app.run(port=5001, debug=True)
