import React, { useMemo, useState } from 'react';
import { LANGUAGES, RATING_PRESETS, SORT_OPTIONS } from '../utils/movieHelpers';
import './FilterPanel.css';

function FilterPanel({
  filters,
  genres,
  onFilterChange,
  onReset,
  isOpen,
  onClose,
}) {
  const [genreSearch, setGenreSearch] = useState('');

  const filteredGenres = useMemo(() => {
    const q = genreSearch.trim().toLowerCase();
    if (!q) return genres;
    return genres.filter((g) => g.name.toLowerCase().includes(q));
  }, [genres, genreSearch]);

  const toggleGenre = (genreId) => {
    const exists = filters.genreIds.includes(genreId);
    const next = exists
      ? filters.genreIds.filter((id) => id !== genreId)
      : [...filters.genreIds, genreId];
    onFilterChange({ genreIds: next });
  };

  return (
    <>
      <div
        className={`filter-backdrop ${isOpen ? 'is-open' : ''}`}
        onClick={onClose}
        aria-hidden="true"
      />
      <aside
        className={`filter-panel ${isOpen ? 'is-open' : ''}`}
        aria-label="Filter movies"
      >
        <div className="filter-panel__header">
          <h2>Filters</h2>
          <div className="filter-panel__header-actions">
            <button
              type="button"
              className="filter-panel__reset-link"
              onClick={() => {
                setGenreSearch('');
                onReset();
              }}
            >
              Reset
            </button>
            <button
              type="button"
              className="filter-panel__close-btn"
              onClick={onClose}
              aria-label="Close filters"
            >
              ×
            </button>
          </div>
        </div>

        <div className="filter-group">
          <label htmlFor="filter-sort">Sort By</label>
          <select
            id="filter-sort"
            value={filters.sort}
            onChange={(e) => onFilterChange({ sort: e.target.value })}
          >
            {SORT_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label htmlFor="filter-language">Language</label>
          <select
            id="filter-language"
            value={filters.language}
            onChange={(e) => onFilterChange({ language: e.target.value })}
          >
            {LANGUAGES.map((lang) => (
              <option key={lang.code || 'all'} value={lang.code}>
                {lang.label}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label htmlFor="filter-year">Release Year</label>
          <input
            id="filter-year"
            type="number"
            min="1900"
            max="2030"
            placeholder="e.g. 2024"
            value={filters.release_year}
            onChange={(e) => onFilterChange({ release_year: e.target.value })}
          />
        </div>

        <div className="filter-group">
          <div className="filter-group__label-row">
            <label htmlFor="filter-rating">Minimum Rating</label>
            <span className="filter-group__value">
              {filters.min_rating ? `★ ${filters.min_rating}+` : 'Any'}
            </span>
          </div>
          <div className="rating-chips">
            {RATING_PRESETS.map((preset) => (
              <button
                key={preset.label}
                type="button"
                className={`rating-chip ${
                  String(filters.min_rating) === preset.value ? 'is-selected' : ''
                }`}
                onClick={() => onFilterChange({ min_rating: preset.value })}
              >
                {preset.label}
              </button>
            ))}
          </div>
          <input
            id="filter-rating"
            type="range"
            min="0"
            max="9.5"
            step="0.5"
            value={filters.min_rating || 0}
            onChange={(e) => {
              const val = Number(e.target.value);
              onFilterChange({ min_rating: val > 0 ? String(val) : '' });
            }}
            className="rating-slider"
            aria-label="Minimum rating slider"
          />
        </div>

        <div className="filter-group">
          <label htmlFor="filter-genre-search">Genres</label>
          <input
            id="filter-genre-search"
            type="text"
            placeholder="Filter genre list..."
            value={genreSearch}
            onChange={(e) => setGenreSearch(e.target.value)}
          />
          <div className="genre-chips">
            {filteredGenres.map((genre) => {
              const active = filters.genreIds.includes(genre.genre_id);
              return (
                <button
                  key={genre.genre_id}
                  type="button"
                  className={`genre-chip ${active ? 'is-selected' : ''}`}
                  onClick={() => toggleGenre(genre.genre_id)}
                  aria-pressed={active}
                >
                  {genre.name}
                </button>
              );
            })}
            {filteredGenres.length === 0 && (
              <p className="filter-empty">No matching genres</p>
            )}
          </div>
        </div>
      </aside>
    </>
  );
}

export default FilterPanel;
