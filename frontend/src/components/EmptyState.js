import React from 'react';
import './EmptyState.css';

function EmptyState({ title = 'No movies found', description, onReset }) {
  return (
    <div className="empty-state">
      <div className="empty-state__icon" aria-hidden="true">
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <rect x="2" y="2" width="20" height="20" rx="2.18" ry="2.18" />
          <line x1="7" y1="2" x2="7" y2="22" />
          <line x1="17" y1="2" x2="17" y2="22" />
          <line x1="2" y1="12" x2="22" y2="12" />
          <line x1="2" y1="7" x2="7" y2="7" />
          <line x1="2" y1="17" x2="7" y2="17" />
          <line x1="17" y1="17" x2="22" y2="17" />
          <line x1="17" y1="7" x2="22" y2="7" />
        </svg>
      </div>
      <h3>{title}</h3>
      <p>
        {description ||
          'Try adjusting your search keywords, lowering the minimum rating, or clearing active filters.'}
      </p>
      {onReset && (
        <button type="button" className="empty-state__btn" onClick={onReset}>
          Reset All Filters
        </button>
      )}
    </div>
  );
}

export default EmptyState;
