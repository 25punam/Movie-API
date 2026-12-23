import React from 'react';
import MovieCard from './MovieCard';
import './MovieGrid.css';

function MovieGrid({ movies, onSelectMovie }) {
  return (
    <div className="movie-grid">
      {movies.map((movie) => (
        <MovieCard
          key={movie.id || movie.movie_id}
          movie={movie}
          onSelect={onSelectMovie}
        />
      ))}
    </div>
  );
}

export default MovieGrid;
