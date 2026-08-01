"""
Find Your Movie - simple filter-first movie finder.
No chat interface, no sidebar/history. Filters (genre, release years,
number of results, minimum IMDb rating) are the primary controls; free-text
description is optional and secondary. Clicking any movie opens a simple
detail popup: plot, real IMDb rating, and real "where to watch" data.
Requires api_server.py running on http://localhost:5001.
"""

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Find Your Movie",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    #root > div:nth-child(1) > div > div > div > div { padding: 0rem !important; }
    .stAppHeader { display: none !important; }
    .stMainBlockContainer { padding: 0rem !important; max-width: 100% !important; }
    footer { display: none !important; }
    header { display: none !important; }
    html, body, [data-testid="stAppViewContainer"] {
        background-color: #0b0c10 !important;
        color: #f1f5f9;
        margin: 0;
        padding: 0;
    }
</style>
""", unsafe_allow_html=True)

HTML_APP = r"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Find Your Movie</title>

    <script src="https://cdn.tailwindcss.com"></script>
    <script>
      tailwind.config = {
        theme: { extend: { fontFamily: {
          serif: ['Playfair Display', 'serif'],
          sans: ['Inter', 'sans-serif'],
        } } }
      }
    </script>

    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Playfair+Display:ital,wght@1,400;1,600;1,700&display=swap" rel="stylesheet">

    <script src="https://unpkg.com/react@18/umd/react.production.min.js" crossorigin></script>
    <script src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js" crossorigin></script>
    <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
    <script src="https://unpkg.com/lucide@latest"></script>

    <style>
        body {
            font-family: 'Inter', sans-serif;
            background-color: #0b0c10;
            color: #f1f5f9;
            margin: 0;
            padding: 0;
        }
        .custom-scrollbar::-webkit-scrollbar { width: 4px; }
        .custom-scrollbar::-webkit-scrollbar-track { background: transparent; }
        .custom-scrollbar::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.1); border-radius: 4px; }
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(6px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .animate-fadeIn { animation: fadeIn 0.25s ease-out forwards; }
    </style>
</head>
<body>
    <div id="root"></div>

    <script type="text/babel">
        const { useState, useEffect } = React;
        const API = 'http://localhost:5001';

        function App() {
          const [genreOptions, setGenreOptions] = useState(['Any']);
          const [popularMovies, setPopularMovies] = useState([]);

          const [selectedGenre, setSelectedGenre] = useState('Any');
          const [minRating, setMinRating] = useState(0);
          const [startYear, setStartYear] = useState(1950);
          const [endYear, setEndYear] = useState(new Date().getFullYear());
          const [numResults, setNumResults] = useState(6);
          const [description, setDescription] = useState('');

          const [results, setResults] = useState([]);
          const [isSearching, setIsSearching] = useState(false);
          const [hasSearched, setHasSearched] = useState(false);
          const [errorMsg, setErrorMsg] = useState(null);

          const [selectedMovie, setSelectedMovie] = useState(null);
          const [isLoadingDetails, setIsLoadingDetails] = useState(false);

          useEffect(() => {
            fetch(`${API}/api/genres`)
              .then(res => res.json())
              .then(data => setGenreOptions(['Any', ...Object.keys(data).sort()]))
              .catch(() => setGenreOptions(['Any']));

            fetch(`${API}/api/popular`)
              .then(res => res.json())
              .then(data => setPopularMovies(data.results || []))
              .catch(() => setPopularMovies([]));
          }, []);

          useEffect(() => {
            if (window.lucide) window.lucide.createIcons();
          });

          const handleFindMovies = () => {
            setIsSearching(true);
            setHasSearched(true);
            setErrorMsg(null);

            const params = new URLSearchParams({
              n: numResults,
              min_rating: minRating,
              start_year: startYear,
              end_year: endYear,
            });
            if (selectedGenre && selectedGenre !== 'Any') params.set('genre', selectedGenre);
            if (description.trim()) params.set('q', description.trim());

            fetch(`${API}/api/search?${params.toString()}`)
              .then(res => {
                if (!res.ok) throw new Error(`API returned ${res.status}`);
                return res.json();
              })
              .then(data => {
                setResults(data.results || []);
                setIsSearching(false);
              })
              .catch(err => {
                setErrorMsg(`Couldn't reach the search API. Make sure api_server.py is running on port 5001. (${err.message})`);
                setIsSearching(false);
              });
          };

          const openMovieDetails = (movieId) => {
            setSelectedMovie({ loading: true });
            setIsLoadingDetails(true);
            fetch(`${API}/api/movie/${movieId}`)
              .then(res => res.json())
              .then(data => {
                setSelectedMovie(data);
                setIsLoadingDetails(false);
              })
              .catch(() => {
                setSelectedMovie({ error: "Couldn't load details for this movie." });
                setIsLoadingDetails(false);
              });
          };

          return (
            <div className="min-h-screen bg-[#0b0c10] text-slate-100">

              {/* HEADER */}
              <div className="text-center pt-14 pb-8 px-4">
                <h1 className="font-serif italic text-5xl md:text-6xl text-white mb-3">Find Your Movie</h1>
                <p className="text-sm text-slate-400 max-w-lg mx-auto">
                  Set your filters below to discover real movies, matched live from TMDB and IMDb.
                </p>
              </div>

              {/* FILTERS - primary interface */}
              <div className="max-w-4xl mx-auto px-4 mb-6">
                <div className="bg-[#14161f] border border-white/10 rounded-2xl p-5 md:p-6">
                  <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-4">

                    <div>
                      <label className="text-[11px] text-slate-400 block mb-1.5">Genre</label>
                      <select
                        value={selectedGenre}
                        onChange={(e) => setSelectedGenre(e.target.value)}
                        className="w-full bg-[#0b0c10] border border-white/10 rounded-lg px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-amber-500/50"
                      >
                        {genreOptions.map(g => <option key={g} value={g}>{g}</option>)}
                      </select>
                    </div>

                    <div>
                      <label className="text-[11px] text-slate-400 block mb-1.5">Release years</label>
                      <div className="flex items-center gap-1.5">
                        <input type="number" value={startYear} min="1900" max={endYear}
                          onChange={(e) => setStartYear(Number(e.target.value))}
                          className="w-full bg-[#0b0c10] border border-white/10 rounded-lg px-2 py-2 text-xs text-slate-100 focus:outline-none focus:border-amber-500/50" />
                        <span className="text-slate-500 text-xs">-</span>
                        <input type="number" value={endYear} min={startYear} max="2030"
                          onChange={(e) => setEndYear(Number(e.target.value))}
                          className="w-full bg-[#0b0c10] border border-white/10 rounded-lg px-2 py-2 text-xs text-slate-100 focus:outline-none focus:border-amber-500/50" />
                      </div>
                    </div>

                    <div>
                      <label className="text-[11px] text-slate-400 block mb-1.5">
                        Number of movies: <span className="text-amber-400 font-semibold">{numResults}</span>
                      </label>
                      <input type="range" min="1" max="15" value={numResults}
                        onChange={(e) => setNumResults(Number(e.target.value))}
                        className="w-full accent-amber-500 mt-2.5" />
                    </div>

                    <div>
                      <label className="text-[11px] text-slate-400 block mb-1.5">
                        Minimum IMDb rating: <span className="text-amber-400 font-semibold">{minRating}</span>
                      </label>
                      <input type="range" min="0" max="9" step="0.5" value={minRating}
                        onChange={(e) => setMinRating(Number(e.target.value))}
                        className="w-full accent-amber-500 mt-2.5" />
                    </div>

                  </div>

                  <div className="mb-4">
                    <label className="text-[11px] text-slate-400 block mb-1.5">Describe what you want (optional)</label>
                    <input
                      type="text"
                      value={description}
                      onChange={(e) => setDescription(e.target.value)}
                      onKeyDown={(e) => e.key === 'Enter' && handleFindMovies()}
                      placeholder="e.g. jungle setting survival, movie with Tom Hanks, time travel twist ending"
                      className="w-full bg-[#0b0c10] border border-white/10 rounded-lg px-3 py-2.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-amber-500/50"
                    />
                  </div>

                  <button
                    onClick={handleFindMovies}
                    className="w-full bg-amber-500 hover:bg-amber-400 text-black font-semibold text-sm py-2.5 rounded-lg transition"
                  >
                    Find Movies
                  </button>
                </div>
              </div>

              {/* RESULTS */}
              <div className="max-w-6xl mx-auto px-4 mb-12">
                {isSearching && (
                  <div className="text-center text-slate-400 text-sm py-8">Searching TMDB & IMDb...</div>
                )}

                {errorMsg && (
                  <div className="bg-red-950/40 border border-red-500/30 text-red-300 text-sm rounded-xl p-4 mb-6">
                    {errorMsg}
                  </div>
                )}

                {!isSearching && hasSearched && results.length === 0 && !errorMsg && (
                  <div className="text-center text-slate-400 text-sm py-8">
                    No movies found matching those filters. Try loosening them.
                  </div>
                )}

                {results.length > 0 && (
                  <p className="text-sm text-slate-300 mb-4">
                    Found <span className="text-amber-400 font-semibold">{results.length}</span> movie{results.length !== 1 ? 's' : ''}
                  </p>
                )}

                {results.length > 0 && (
                  <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
                    {results.map((movie, idx) => (
                      <div
                        key={idx}
                        onClick={() => openMovieDetails(movie.id)}
                        className="bg-[#14161f] border border-white/10 rounded-xl overflow-hidden cursor-pointer hover:border-amber-500/50 transition group"
                      >
                        <div className="relative h-56">
                          <img
                            src={movie.poster || 'https://via.placeholder.com/300x450?text=No+Poster'}
                            className="w-full h-full object-cover"
                          />
                          <div className="absolute top-2 right-2 bg-black/70 backdrop-blur px-2 py-1 rounded text-[11px] font-bold text-amber-400">
                            IMDb {movie.imdbRating}
                          </div>
                        </div>
                        <div className="p-3">
                          <h3 className="text-sm font-semibold text-white truncate">{movie.title}</h3>
                          <p className="text-[11px] text-slate-500 mb-1.5">{movie.year}</p>
                          <p className="text-[11px] text-slate-400 line-clamp-2">{movie.overview}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* POPULAR NOW - decorative carousel, real live data */}
              {popularMovies.length > 0 && (
                <div className="max-w-6xl mx-auto px-4 pb-16">
                  <h2 className="text-sm font-semibold text-slate-300 mb-3">Popular Right Now</h2>
                  <div className="flex gap-3 overflow-x-auto custom-scrollbar pb-2">
                    {popularMovies.map((movie) => (
                      <div
                        key={movie.id}
                        onClick={() => openMovieDetails(movie.id)}
                        className="flex-shrink-0 w-32 cursor-pointer group"
                      >
                        <div className="relative h-44 rounded-lg overflow-hidden border border-white/10 group-hover:border-amber-500/50 transition">
                          <img
                            src={movie.image || 'https://via.placeholder.com/300x450?text=No+Poster'}
                            className="w-full h-full object-cover"
                          />
                        </div>
                        <p className="text-[11px] text-slate-300 mt-1.5 truncate">{movie.title}</p>
                        <p className="text-[10px] text-slate-500">{movie.year}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* SIMPLE DETAIL MODAL - plot, real IMDb rating, where to watch. Nothing else. */}
              {selectedMovie && (
                <div
                  className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4"
                  onClick={() => setSelectedMovie(null)}
                >
                  <div
                    className="bg-[#14161f] border border-white/10 rounded-2xl max-w-lg w-full p-6 relative animate-fadeIn"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <button
                      onClick={() => setSelectedMovie(null)}
                      className="absolute top-4 right-4 text-slate-400 hover:text-white"
                    >
                      <i data-lucide="x" className="w-5 h-5"></i>
                    </button>

                    {selectedMovie.loading && (
                      <div className="text-center text-slate-400 text-sm py-10">Loading...</div>
                    )}

                    {selectedMovie.error && (
                      <div className="text-center text-red-300 text-sm py-10">{selectedMovie.error}</div>
                    )}

                    {!selectedMovie.loading && !selectedMovie.error && selectedMovie.title && (
                      <div className="flex flex-col md:flex-row gap-4">
                        <img
                          src={selectedMovie.poster || 'https://via.placeholder.com/300x450?text=No+Poster'}
                          className="w-full md:w-40 h-56 md:h-60 object-cover rounded-xl flex-shrink-0"
                        />
                        <div className="flex-1">
                          <h3 className="text-lg font-bold text-white mb-1">
                            {selectedMovie.title} <span className="text-slate-400 font-normal text-sm">({selectedMovie.year})</span>
                          </h3>
                          <div className="mb-3">
                            <span className="text-[11px] font-bold text-amber-400 bg-amber-500/10 border border-amber-500/30 px-2 py-0.5 rounded">
                              IMDb {selectedMovie.imdb_rating}
                            </span>
                          </div>
                          <p className="text-xs text-slate-300 mb-4 leading-relaxed">{selectedMovie.overview}</p>

                          <div>
                            <p className="text-[11px] text-slate-400 font-semibold mb-1.5">Where to watch</p>
                            {selectedMovie.where_to_watch && selectedMovie.where_to_watch.length > 0 ? (
                              <div className="flex flex-wrap gap-1.5">
                                {selectedMovie.where_to_watch.map((provider) => (
                                  <span key={provider} className="text-[11px] bg-white/5 border border-white/10 px-2 py-1 rounded text-slate-200">
                                    {provider}
                                  </span>
                                ))}
                              </div>
                            ) : (
                              <p className="text-[11px] text-slate-500">No streaming/rental info available.</p>
                            )}
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )}

            </div>
          );
        }

        ReactDOM.createRoot(document.getElementById('root')).render(<App />);

        // Auto-resize the Streamlit iframe to match actual content height,
        // so there's no leftover blank space when content is shorter than
        // the fixed height, and no clipping when it's taller.
        function resizeFrame() {
          if (window.frameElement) {
            const height = document.documentElement.scrollHeight;
            window.frameElement.style.height = height + 'px';
          }
        }

        const resizeObserver = new ResizeObserver(() => resizeFrame());
        resizeObserver.observe(document.body);
        window.addEventListener('load', resizeFrame);
        setTimeout(resizeFrame, 300);
        setTimeout(resizeFrame, 1000);
    </script>
</body>
</html>
"""

components.html(HTML_APP, height=900, scrolling=False)
