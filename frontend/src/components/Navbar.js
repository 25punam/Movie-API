import React, { useEffect, useState } from 'react';
import './Navbar.css';

function Navbar({ query, onQueryChange, onResetHome, activeFilterCount, onToggleFilters }) {
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const handleScroll = () => setScrolled(window.scrollY > 24);
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const handleSubmit = (e) => {
    e.preventDefault();
    onQueryChange(query);
  };

  return (
    <header className={`navbar ${scrolled ? 'navbar--scrolled' : ''}`}>
      <div className="navbar__inner">
        <button
          type="button"
          className="navbar__brand"
          onClick={onResetHome}
          aria-label="CineVault home"
        >
          <svg
            className="navbar__logo"
            viewBox="0 0 32 32"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            aria-hidden="true"
          >
            <rect width="32" height="32" rx="8" fill="#e50914" />
            <path d="M12.5 9.5L23.5 16L12.5 22.5V9.5Z" fill="#ffffff" />
          </svg>
          <span className="navbar__title">
            Cine<span>Vault</span>
          </span>
        </button>

        <form className="navbar__search" onSubmit={handleSubmit} role="search">
          <svg
            className="navbar__search-icon"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <circle cx="11" cy="11" r="8" />
            <line x1="21" y1="21" x2="16.65" y2="16.65" />
          </svg>
          <input
            type="search"
            value={query}
            onChange={(e) => onQueryChange(e.target.value)}
            placeholder="Search movies by title or story..."
            aria-label="Search movies"
            className="navbar__search-input"
          />
          {query && (
            <button
              type="button"
              className="navbar__clear-btn"
              onClick={() => onQueryChange('')}
              aria-label="Clear search"
            >
              ×
            </button>
          )}
        </form>

        <button
          type="button"
          className="navbar__filter-btn"
          onClick={onToggleFilters}
          aria-label="Toggle filters"
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <line x1="4" y1="6" x2="20" y2="6" />
            <line x1="7" y1="12" x2="17" y2="12" />
            <line x1="10" y1="18" x2="14" y2="18" />
          </svg>
          <span className="navbar__filter-label">Filters</span>
          {activeFilterCount > 0 && (
            <span className="navbar__badge">{activeFilterCount}</span>
          )}
        </button>
      </div>
    </header>
  );
}

export default Navbar;
