import React, { useEffect, useState } from 'react';
import {
  PLACEHOLDER_POSTER,
  formatNumber,
  formatRating,
  formatReleaseDate,
  getGenreNames,
  getLanguageLabel,
  normalizeImageUrl,
} from '../utils/movieHelpers';
import './MovieModal.css';

function MovieModal({ movie, onClose }) {
  const [posterFailed, setPosterFailed] = useState(false);

  useEffect(() => {
    setPosterFailed(false);
  }, [movie]);

  useEffect(() => {
    if (!movie) return undefined;
    const handleKey = (e) => {
      if (e.key === 'Escape') onClose();
    };
    const originalOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    window.addEventListener('keydown', handleKey);
    return () => {
      document.body.style.overflow = originalOverflow;
      window.removeEventListener('keydown', handleKey);
    };
  }, [movie, onClose]);

  if (!movie) return null;

  const backdropUrl = normalizeImageUrl(movie.backdrop_url || movie.poster_url);
  const posterUrl = normalizeImageUrl(movie.poster_url || movie.poster_path);
  const genres = getGenreNames(movie.genres);
  const rating = formatRating(movie.vote_average);

  return (
    <div
      className="modal-backdrop"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-labelledby="movie-modal-title"
    >
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <button
          type="button"
          className="modal-close"
          onClick={onClose}
          aria-label="Close movie details"
        >
          ×
        </button>

        <div className="modal-hero">
          {backdropUrl && (
            <div
              className="modal-hero__backdrop"
              style={{ backgroundImage: `url("${backdropUrl}")` }}
              aria-hidden="true"
            />
          )}
          <div className="modal-hero__scrim" aria-hidden="true" />
        </div>

        <div className="modal-body">
          <div className="modal-poster-wrap">
            <img
              src={!posterFailed && posterUrl ? posterUrl : PLACEHOLDER_POSTER}
              alt={movie.title}
              onError={() => setPosterFailed(true)}
              className={movie.adult ? 'is-adult' : ''}
            />
          </div>

          <div className="modal-info">
            <h2 id="movie-modal-title" className="modal-title">
              {movie.title}
            </h2>
            {movie.original_title && movie.original_title !== movie.title && (
              <p className="modal-original-title">Original title: {movie.original_title}</p>
            )}

            <div className="modal-badges">
              <span className="modal-badge modal-badge--rating">
                ★ {rating}/10
                {movie.vote_count > 0 && (
                  <small> ({formatNumber(movie.vote_count)} votes)</small>
                )}
              </span>
              <span className="modal-badge">{formatReleaseDate(movie.release_date)}</span>
              <span className="modal-badge">{getLanguageLabel(movie.original_language)}</span>
              {movie.popularity > 0 && (
                <span className="modal-badge">
                  Popularity {Number(movie.popularity).toFixed(1)}
                </span>
              )}
              {movie.adult && (
                <span className="modal-badge modal-badge--adult">18+ Adult</span>
              )}
            </div>

            {genres.length > 0 && (
              <div className="modal-genres">
                {genres.map((g) => (
                  <span key={g} className="modal-genre-chip">
                    {g}
                  </span>
                ))}
              </div>
            )}

            <div className="modal-section">
              <h3>Overview</h3>
              <p>{movie.overview || 'No synopsis available for this title yet.'}</p>
            </div>

            <div className="modal-footer-meta">
              <span>TMDB ID: {movie.movie_id}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default MovieModal;
