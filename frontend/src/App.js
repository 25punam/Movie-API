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

const API_BASE_URL = (process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000').replace(
  /\/+$/,
  ''
);
const PAGE_SIZE = 20;

const DEFAULT_FILTERS = {
  q: '',
  language: '',
  genreIds: [],
  min_rating: '',
  release_year: '',
  sort: 'popularity',
};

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
  const abortRef = useRef(null);

  // Fetch full genre list once so filter chips stay complete across queries.
  useEffect(() => {
    let active = true;
    axios
      .get(`${API_BASE_URL}/api/genres/`, { timeout: 8000 })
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

  // Debounce navbar search input before triggering API request.
  useEffect(() => {
    const trimmed = searchInput.trim();
    if (trimmed === filters.q) return undefined;
    const timer = setTimeout(() => {
      setFilters((prev) => ({ ...prev, q: trimmed }));
      setPage(1);
    }, 350);
    return () => clearTimeout(timer);
  }, [searchInput, filters.q]);

  const fetchMovies = useCallback(async (activeFilters, pageNum) => {
    if (abortRef.current) {
      abortRef.current.abort();
    }
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    setError(null);

    try {
      const params = {
        page: pageNum,
        limit: PAGE_SIZE,
        sort: activeFilters.sort || 'popularity',
      };
      if (activeFilters.q) params.q = activeFilters.q;
      if (activeFilters.language) params.language = activeFilters.language;
      if (activeFilters.genreIds.length > 0) {
        params.genre = activeFilters.genreIds.join(',');
      }
      if (activeFilters.min_rating) params.min_rating = activeFilters.min_rating;
      if (activeFilters.release_year) params.release_year = activeFilters.release_year;

      const response = await axios.get(`${API_BASE_URL}/api/search/`, {
        params,
        timeout: 12000,
        signal: controller.signal,
      });

      const data = response.data || {};
      const list = Array.isArray(data.movies) ? data.movies : [];
      const total = Number(data.total_count ?? list.length);
      const computedPages = Number(
        data.total_pages ?? Math.max(1, Math.ceil(total / PAGE_SIZE))
      );

      setMovies(list);
      setTotalCount(total);
      setTotalPages(Math.max(1, computedPages));

      const isDefaultBrowse =
        !activeFilters.q &&
        !activeFilters.language &&
        activeFilters.genreIds.length === 0 &&
        !activeFilters.min_rating &&
        !activeFilters.release_year &&
        pageNum === 1;

      if (isDefaultBrowse && list.length > 0) {
        setFeaturedMovies(list.slice(0, 5));
      }
    } catch (err) {
      if (axios.isCancel(err) || err.code === 'ERR_CANCELED') {
        return;
      }
      if (err.code === 'ECONNABORTED') {
        setError('Request timed out while contacting the API. Please try again.');
      } else if (err.message === 'Network Error') {
        setError(
          `Cannot reach the backend API at ${API_BASE_URL}. Make sure Django is running and CORS is enabled.`
        );
      } else if (err.response) {
        setError(
          err.response.data?.detail || `Server responded with status ${err.response.status}.`
        );
      } else {
        setError(err.message || 'An unexpected error occurred.');
      }
      setMovies([]);
      setTotalCount(0);
      setTotalPages(1);
    } finally {
      if (abortRef.current === controller) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    fetchMovies(filters, page);
    return () => {
      if (abortRef.current) {
        abortRef.current.abort();
      }
    };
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
