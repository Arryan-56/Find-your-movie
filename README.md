# Find Your Movie

A live movie discovery app. Set filters (genre, minimum rating, release
year range, number of results) or describe a mood, scene, or plot idea in
plain text — get real movies, matched live from TMDB and IMDb. No static
dataset, so results are always current.

## Problem

Most recommender projects rely on a fixed, aging dataset (like MovieLens).
This project solves a different problem: **on-demand discovery** — "I'm in
this mood, I want something like this, what should I watch right now?" —
using live movie metadata instead.

## How it works

1. **Filters** (primary interface): genre, minimum IMDb rating, release
   year range, number of results
2. **Free-text description** (optional): e.g. "jungle setting survival,"
   "time travel twist ending," "movie with Tom Hanks"
   - The query is split into meaningful words (filler words like "a,"
     "the," "movie" are dropped) and each is checked against TMDB's
     keyword database
   - A direct title/text search also runs, to catch actor names and exact
     titles
   - All matches are combined into one candidate pool
3. **Ranking**: candidates are scored using a blend of:
   - 65% TF-IDF cosine similarity (how well the movie's plot matches your
     description)
   - 20% popularity (vote count)
   - 15% quality (average rating)

   This blend matters — pure text similarity alone would let an obscure
   movie win just for repeating a keyword literally (e.g. a 1930s cartoon
   titled "Jungle" beating a real jungle-survival movie). Blending in
   popularity and quality keeps results relevant *and* legitimate.
4. **Real IMDb ratings**: only the top-ranked shortlist gets enriched with
   real IMDb ratings (via OMDb), fetched in parallel for speed, since
   enriching the full candidate pool sequentially was the main performance
   bottleneck during development.
5. **Real "where to watch"**: clicking a movie fetches real streaming/
   rental availability (TMDB's watch-provider data, powered by JustWatch).

## APIs used

- **[TMDB API](https://www.themoviedb.org/documentation/api)** — genres,
  Discover, Search, Keyword Search, movie details, watch providers, popular
  movies
- **[OMDb API](http://www.omdbapi.com/)** — real IMDb ratings, via each
  movie's IMDb ID

Both free for this scale of use.

## Architecture

```
Browser (Streamlit page embedding a React/HTML frontend)
        │
        ▼
Flask API (api_server.py) — localhost:5001
        │
        ▼
content_search.py (ranking logic) + api_client.py (TMDB/OMDb calls)
        │
        ▼
TMDB API + OMDb API (live internet data)
```

## Project Structure

```
find-your-movie/
├── api_client.py       # TMDB + OMDb API wrappers
├── content_search.py   # candidate pool building + TF-IDF ranking
├── api_server.py       # Flask API bridging frontend to backend logic
├── app.py              # Streamlit page embedding the React frontend
├── requirements.txt
├── run_app.bat          # one-click launcher (starts both servers)
├── .gitignore
└── README.md
```

## Setup

1. Get a free [TMDB API key](https://www.themoviedb.org/settings/api)
2. Get a free [OMDb API key](http://www.omdbapi.com/apikey.aspx)
3. Create a `.env` file in the project root:
   ```
   TMDB_API_KEY=your_tmdb_key_here
   OMDB_API_KEY=your_omdb_key_here
   ```
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Run it (two options):

   **Option A — one click (Windows):**
   ```
   run_app.bat
   ```
   Starts the API server and the frontend automatically.

   **Option B — manual (two terminals):**
   ```bash
   # Terminal 1
   python api_server.py

   # Terminal 2
   streamlit run app.py
   ```

## Key design decisions

- **No local dataset** — always current, no stale data, no storage overhead.
- **Filters-first UI** — genre/rating/year/count are the primary controls;
  free-text search is optional and secondary, not the main interaction.
- **Word-level keyword search** — TMDB keyword tags are single concepts
  ("jungle," "heist"), so multi-word queries are split and searched
  term-by-term rather than as one literal phrase.
- **Blended ranking, not pure text similarity** — prevents obscure
  keyword-matching titles from beating genuinely relevant, well-known
  movies.
- **Capped + parallelized enrichment** — only the best-ranked shortlist
  gets real IMDb lookups, and those run concurrently, keeping searches
  fast despite each lookup needing two external API calls.
- **No fake/mocked data** — ratings, posters, overviews, and streaming
  availability are all real, live API data.

## Example queries that work well

- "jungle setting survival"
- "time travel twist ending"
- "heist movie clever villain"
- "detective solving a murder"
- "movie with Tom Hanks"
  
## Screenshots

![Filter UI](Screenshot 2026-07-31 084131.png)
![Search results](Screenshot 2026-07-31 084313.png)
## Future Improvements

- Local response caching (e.g. `requests-cache`) to cut repeated API calls
- "Surprise me" random-discovery mode within active filters
- TV show support alongside movies
- Public deployment (Streamlit Community Cloud) with API keys as app secrets
