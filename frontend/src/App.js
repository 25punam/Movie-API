import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import axios from 'axios';
import Navbar from './components/Navbar';
import HeroBanner from './components/HeroBanner';
import FilterPanel from './components/FilterPanel';
import MovieGrid from './components/MovieGrid';
import MovieModal from './components/MovieModal';
import SkeletonGrid from './components/SkeletonGrid';
import EmptyState from './components/EmptyState';
import ErrorMessage from './components/ErrorMessage';
import Pagination from './components/Pagination';
import {
  FALLBACK_GENRES,
  SORT_OPTIONS,
  formatNumber,
  getLanguageLabel,
} from './utils/movieHelpers';
import './App.css';

const PUBLIC_BASE = process.env.PUBLIC_URL || '';
const PAGE_SIZE = 20;

const DEFAULT_FILTERS = {
  q: '',
  language: '',
  genreIds: [],
  min_rating: '',
  release_year: '',
  sort: 'popularity',
};

function compareMovies(a, b, sortKey) {
  switch (sortKey) {
    case 'rating':
      return (
        (b.vote_average || 0) - (a.vote_average || 0) ||
        (b.vote_count || 0) - (a.vote_count || 0) ||
        (b.popularity || 0) - (a.popularity || 0)
      );
    case 'release_date': {
      const da = a.release_date || '';
      const db = b.release_date || '';
      return db.localeCompare(da) || (b.popularity || 0) - (a.popularity || 0);
    }
    case 'oldest': {
      const da = a.release_date || '9999-99-99';
      const db = b.release_date || '9999-99-99';
      return da.localeCompare(db) || (b.popularity || 0) - (a.popularity || 0);
    }
    case 'title':
      return (
        (a.title || '').localeCompare(b.title || '') ||
        (b.popularity || 0) - (a.popularity || 0)
      );
    case 'popularity':
    default:
      return (
        (b.popularity || 0) - (a.popularity || 0) ||
        (b.vote_average || 0) - (a.vote_average || 0)
      );
  }
}

function App() {
  const [movies, setMovies] = useState([]);
  const [featuredMovies, setFeaturedMovies] = useState([]);
  const [genres, setGenres] = useState(FALLBACK_GENRES);
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [searchInput, setSearchInput] = useState('');
  const [page, setPage] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedMovie, setSelectedMovie] = useState(null);
  const [isFilterOpen, setIsFilterOpen] = useState(false);

  const resultsRef = useRef(null);
  const allMoviesRef = useRef(null);

  // Load static genre list once on mount.
  useEffect(() => {
    let active = true;
    axios
      .get(`${PUBLIC_BASE}/genres.json`, { timeout: 8000 })
      .then((res) => {
        const list = res.data?.genres;
        if (active && Array.isArray(list) && list.length > 0) {
          setGenres(list);
        }
      })
      .catch(() => {
        // Silently keep built-in TMDB genre fallback list.
      });
    return () => {
      active = false;
    };
  }, []);

  // Debounce navbar search input before updating active filters.
  useEffect(() => {
    const trimmed = searchInput.trim();
    if (trimmed === filters.q) return undefined;
    const timer = setTimeout(() => {
      setFilters((prev) => ({ ...prev, q: trimmed }));
      setPage(1);
    }, 250);
    return () => clearTimeout(timer);
  }, [searchInput, filters.q]);

  const applyFilters = useCallback((sourceList, activeFilters, pageNum) => {
    const query = (activeFilters.q || '').trim().toLowerCase();
    const minRating = activeFilters.min_rating ? Number(activeFilters.min_rating) : null;
    const releaseYear = activeFilters.release_year ? String(activeFilters.release_year) : '';
    const lang = activeFilters.language || '';
    const requiredGenres = activeFilters.genreIds || [];

    const filtered = sourceList.filter((movie) => {
      if (query) {
        const haystack = `${movie.title || ''} ${movie.original_title || ''} ${movie.overview || ''}`.toLowerCase();
        if (!haystack.includes(query)) return false;
      }
      if (lang && movie.original_language !== lang) return false;
      if (releaseYear && !(movie.release_date || '').startsWith(releaseYear)) return false;
      if (minRating !== null && !Number.isNaN(minRating) && (movie.vote_average || 0) < minRating) {
        return false;
      }
      if (requiredGenres.length > 0) {
        const movieGenreIds = (movie.genres || []).map((g) => g.genre_id);
        if (!requiredGenres.every((gid) => movieGenreIds.includes(gid))) return false;
      }
      return true;
    });

    filtered.sort((a, b) => compareMovies(a, b, activeFilters.sort || 'popularity'));

    const total = filtered.length;
    const computedPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
    const start = (pageNum - 1) * PAGE_SIZE;
    const pageSlice = filtered.slice(start, start + PAGE_SIZE);

    setMovies(pageSlice);
    setTotalCount(total);
    setTotalPages(computedPages);

    const isDefaultBrowse =
      !activeFilters.q &&
      !activeFilters.language &&
      requiredGenres.length === 0 &&
      !activeFilters.min_rating &&
      !activeFilters.release_year &&
      pageNum === 1;

    if (isDefaultBrowse && pageSlice.length > 0) {
      setFeaturedMovies(pageSlice.slice(0, 5));
    }
  }, []);

  const fetchMovies = useCallback(
    async (activeFilters, pageNum) => {
      setError(null);

      if (allMoviesRef.current) {
        applyFilters(allMoviesRef.current, activeFilters, pageNum);
        setLoading(false);
        return;
      }

      setLoading(true);
      try {
        const response = await axios.get(`${PUBLIC_BASE}/movies.json`, {
          timeout: 20000,
        });
        const list = Array.isArray(response.data?.movies) ? response.data.movies : [];
        allMoviesRef.current = list;
        applyFilters(list, activeFilters, pageNum);
      } catch (err) {
        setError(
          err.message || 'Unable to load the movie catalog. Please refresh and try again.'
        );
        setMovies([]);
        setTotalCount(0);
        setTotalPages(1);
      } finally {
        setLoading(false);
      }
    },
    [applyFilters]
  );

  useEffect(() => {
    fetchMovies(filters, page);
  }, [fetchMovies, filters, page]);

  const handleFilterChange = (patch) => {
    setFilters((prev) => ({ ...prev, ...patch }));
    setPage(1);
  };

  const handleReset = () => {
    setSearchInput('');
    setFilters(DEFAULT_FILTERS);
    setPage(1);
    setIsFilterOpen(false);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handlePageChange = (nextPage) => {
    setPage(nextPage);
    if (resultsRef.current) {
      const y = resultsRef.current.getBoundingClientRect().top + window.scrollY - 90;
      window.scrollTo({ top: Math.max(0, y), behavior: 'smooth' });
    }
  };

  const activeFilterChips = useMemo(() => {
    const chips = [];
    if (filters.q) {
      chips.push({
        key: 'q',
        label: `Search: "${filters.q}"`,
        onRemove: () => {
          setSearchInput('');
          handleFilterChange({ q: '' });
        },
      });
    }
    if (filters.language) {
      chips.push({
        key: 'language',
        label: `Language: ${getLanguageLabel(filters.language)}`,
        onRemove: () => handleFilterChange({ language: '' }),
      });
    }
    if (filters.release_year) {
      chips.push({
        key: 'release_year',
        label: `Year: ${filters.release_year}`,
        onRemove: () => handleFilterChange({ release_year: '' }),
      });
    }
    if (filters.min_rating) {
      chips.push({
        key: 'min_rating',
        label: `Rating: ${filters.min_rating}+`,
        onRemove: () => handleFilterChange({ min_rating: '' }),
      });
    }
    filters.genreIds.forEach((gid) => {
      const match = genres.find((g) => g.genre_id === gid);
      chips.push({
        key: `genre-${gid}`,
        label: match ? match.name : `Genre ${gid}`,
        onRemove: () =>
          handleFilterChange({
            genreIds: filters.genreIds.filter((id) => id !== gid),
          }),
      });
    });
    return chips;
  }, [filters, genres]);

  const showHero =
    !filters.q &&
    !filters.language &&
    filters.genreIds.length === 0 &&
    !filters.min_rating &&
    !filters.release_year &&
    page === 1 &&
    featuredMovies.length > 0;

  const currentSortLabel =
    SORT_OPTIONS.find((opt) => opt.value === filters.sort)?.label || 'Most Popular';

  return (
    <div className="app-shell">
      <Navbar
        query={searchInput}
        onQueryChange={setSearchInput}
        onResetHome={handleReset}
        activeFilterCount={activeFilterChips.length}
        onToggleFilters={() => setIsFilterOpen((prev) => !prev)}
      />

      {showHero ? (
        <HeroBanner movies={featuredMovies} onSelectMovie={setSelectedMovie} />
      ) : (
        <div className="navbar-spacer" />
      )}

      <main className="main-container" ref={resultsRef}>
        <FilterPanel
          filters={filters}
          genres={genres}
          onFilterChange={handleFilterChange}
          onReset={handleReset}
          isOpen={isFilterOpen}
          onClose={() => setIsFilterOpen(false)}
        />

        <section className="results-section">
          <div className="results-toolbar">
            <div>
              <h2 className="results-title">
                {filters.q ? `Results for "${filters.q}"` : 'Explore Movies'}
              </h2>
              {!loading && !error && (
                <p className="results-subtitle">
                  {totalCount === 0
                    ? '0 titles matched your criteria'
                    : `Showing ${movies.length} of ${formatNumber(totalCount)} titles · Page ${page} of ${totalPages} · ${currentSortLabel}`}
                </p>
              )}
            </div>
          </div>

          {activeFilterChips.length > 0 && (
            <div className="active-filters" aria-label="Active filters">
              {activeFilterChips.map((chip) => (
                <button
                  key={chip.key}
                  type="button"
                  className="active-chip"
                  onClick={chip.onRemove}
                  aria-label={`Remove filter ${chip.label}`}
                >
                  {chip.label}
                  <span>×</span>
                </button>
              ))}
              <button
                type="button"
                className="active-chip active-chip--clear"
                onClick={handleReset}
              >
                Clear All
              </button>
            </div>
          )}

          {loading ? (
            <SkeletonGrid count={12} />
          ) : error ? (
            <ErrorMessage
              message={error}
              onRetry={() => fetchMovies(filters, page)}
            />
          ) : movies.length === 0 ? (
            <EmptyState
              title={
                totalCount > 0 ? 'No movies on this page' : 'No movies matched your search'
              }
              description={
                totalCount > 0
                  ? 'You may have navigated past the available pages. Return to page 1 or refine your filters.'
                  : undefined
              }
              onReset={handleReset}
            />
          ) : (
            <>
              <MovieGrid movies={movies} onSelectMovie={setSelectedMovie} />
              <Pagination
                page={page}
                totalPages={totalPages}
                onChange={handlePageChange}
              />
            </>
          )}
        </section>
      </main>

      <footer className="app-footer">
        <p>
          <strong>CineVault</strong> · Built with Django REST Framework, PostgreSQL, Celery, Redis &amp; React
        </p>
      </footer>

      <MovieModal movie={selectedMovie} onClose={() => setSelectedMovie(null)} />
    </div>
  );
}

export default App;
