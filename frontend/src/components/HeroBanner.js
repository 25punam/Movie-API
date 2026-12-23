import React, { useEffect, useState } from 'react';
import {
  formatRating,
  getGenreNames,
  getLanguageLabel,
  getReleaseYear,
  normalizeImageUrl,
} from '../utils/movieHelpers';
import './HeroBanner.css';

function HeroBanner({ movies, onSelectMovie }) {
  const [activeIndex, setActiveIndex] = useState(0);

  const featured = (movies || []).slice(0, 5);

  useEffect(() => {
    setActiveIndex(0);
  }, [movies]);

  useEffect(() => {
    if (featured.length <= 1) return undefined;
    const timer = setInterval(() => {
      setActiveIndex((prev) => (prev + 1) % featured.length);
    }, 8000);
    return () => clearInterval(timer);
  }, [featured.length]);

  if (featured.length === 0) return null;

  const current = featured[activeIndex] || featured[0];
  const backdropUrl = normalizeImageUrl(current.backdrop_url || current.poster_url);
  const genres = getGenreNames(current.genres).slice(0, 3);
  const rating = formatRating(current.vote_average);
  const year = getReleaseYear(current.release_date);
  const overview =
    current.overview && current.overview.length > 210
      ? `${current.overview.slice(0, 207).trim()}...`
      : current.overview || 'Explore cast, ratings, release details, and more.';

  return (
    <section className="hero" aria-label="Featured movie">
      {backdropUrl && (
        <div
          className="hero__backdrop"
          style={{ backgroundImage: `url("${backdropUrl}")` }}
          aria-hidden="true"
        />
      )}
      <div className="hero__scrim" aria-hidden="true" />

      <div className="hero__content">
        <div className="hero__eyebrow">
          <span className="hero__dot" />
          Featured Spotlight
        </div>

        <h1 className="hero__title">{current.title}</h1>

        <div className="hero__meta">
          <span className="hero__rating">
            <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
              <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" />
            </svg>
            {rating}
          </span>
          <span className="hero__pill">{year}</span>
          <span className="hero__pill">{getLanguageLabel(current.original_language)}</span>
          {genres.map((genre) => (
            <span key={genre} className="hero__genre">
              {genre}
            </span>
          ))}
        </div>

        <p className="hero__overview">{overview}</p>

        <div className="hero__actions">
          <button
            type="button"
            className="hero__cta"
            onClick={() => onSelectMovie(current)}
          >
            <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
              <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z" />
            </svg>
            View Details
          </button>

          {featured.length > 1 && (
            <div className="hero__dots" role="tablist" aria-label="Choose featured movie">
              {featured.map((item, idx) => (
                <button
                  key={item.id || item.movie_id}
                  type="button"
                  role="tab"
                  aria-selected={idx === activeIndex}
                  aria-label={`Show ${item.title}`}
                  className={`hero__dot-btn ${idx === activeIndex ? 'is-active' : ''}`}
                  onClick={() => setActiveIndex(idx)}
                />
              ))}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

export default HeroBanner;
