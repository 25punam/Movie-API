import React from 'react';
import './Pagination.css';

function Pagination({ page, totalPages, onChange }) {
  if (totalPages <= 1) return null;

  const getPageNumbers = () => {
    if (totalPages <= 7) {
      return Array.from({ length: totalPages }, (_, i) => i + 1);
    }

    const pages = [1];
    const left = Math.max(2, page - 1);
    const right = Math.min(totalPages - 1, page + 1);

    if (left > 2) pages.push('ellipsis-left');
    for (let i = left; i <= right; i += 1) {
      pages.push(i);
    }
    if (right < totalPages - 1) pages.push('ellipsis-right');
    pages.push(totalPages);

    return pages;
  };

  return (
    <nav className="pagination" aria-label="Pagination">
      <button
        type="button"
        className="pagination__btn pagination__nav"
        onClick={() => onChange(Math.max(1, page - 1))}
        disabled={page <= 1}
      >
        ← Prev
      </button>

      <div className="pagination__pages">
        {getPageNumbers().map((item) =>
          typeof item === 'string' ? (
            <span key={item} className="pagination__ellipsis">
              …
            </span>
          ) : (
            <button
              key={item}
              type="button"
              className={`pagination__btn ${item === page ? 'is-active' : ''}`}
              onClick={() => onChange(item)}
              aria-current={item === page ? 'page' : undefined}
            >
              {item}
            </button>
          )
        )}
      </div>

      <button
        type="button"
        className="pagination__btn pagination__nav"
        onClick={() => onChange(Math.min(totalPages, page + 1))}
        disabled={page >= totalPages}
      >
        Next →
      </button>
    </nav>
  );
}

export default Pagination;
