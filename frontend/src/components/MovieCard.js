import React, { useState } from 'react';
import {
  PLACEHOLDER_POSTER,
  formatRating,
  getGenreNames,
  getReleaseYear,
  normalizeImageUrl,
} from '../utils/movieHelpers';
import './MovieCard.css';

function MovieCard({ movie, onSelect }) {
  const [imgFailed, setImgFailed] = useState(false);

  const normalizedUrl = normalizeImageUrl(movie.poster_url || movie.poster_path);
  const posterSrc = !imgFailed && normalizedUrl ? normalizedUrl : PLACEHOLDER_POSTER;
  const rating = formatRating(movie.vote_average);
  const year = getReleaseYear(movie.release_date);
  const genres = getGenreNames(movie.genres);

  return (
    <article
      className="movie-card"
      onClick={() => onSelect(movie)}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          onSelect(movie);
        }
      }}
      role="button"
      tabIndex={0}
      aria-label={`View details for ${movie.title}`}
    >
      <div className="movie-card__poster-wrap">
        <img
          src={posterSrc}
          alt={movie.title}
          loading="lazy"
          onError={() => setImgFailed(true)}
          className={`movie-card__poster ${movie.adult ? 'is-adult' : ''}`}
        />

        <div className="movie-card__top-badges">
          <span className="movie-card__rating">
            <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
              <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" />
            </svg>
            {rating}
          </span>
          {movie.adult && <span className="movie-card__adult">18+</span>}
        </div>

        <div className="movie-card__hover-overlay">
          <span className="movie-card__cta">View Details</span>
        </div>
      </div>

      <div className="movie-card__body">
        <h3 className="movie-card__title" title={movie.title}>
          {movie.title}
        </h3>
        <div className="movie-card__meta">
          <span>{year}</span>
          {movie.original_language && (
            <span className="movie-card__lang">{movie.original_language.toUpperCase()}</span>
          )}
        </div>
        {genres.length > 0 && (
          <div className="movie-card__genres">
            {genres.slice(0, 2).map((name) => (
              <span key={name} className="movie-card__genre-tag">
                {name}
              </span>
            ))}
            {genres.length > 2 && (
              <span className="movie-card__genre-tag movie-card__genre-tag--more">
                +{genres.length - 2}
              </span>
            )}
          </div>
        )}
      </div>
    </article>
  );
}

export default MovieCard;
