import React from 'react';
import './SkeletonGrid.css';

function SkeletonGrid({ count = 12 }) {
  return (
    <div className="movie-grid" aria-busy="true" aria-label="Loading movies">
      {Array.from({ length: count }).map((_, idx) => (
        <div key={idx} className="skeleton-card">
          <div className="skeleton-poster shimmer" />
          <div className="skeleton-body">
            <div className="skeleton-line skeleton-line--title shimmer" />
            <div className="skeleton-line skeleton-line--meta shimmer" />
            <div className="skeleton-chips">
              <div className="skeleton-chip shimmer" />
              <div className="skeleton-chip shimmer" />
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

export default SkeletonGrid;
