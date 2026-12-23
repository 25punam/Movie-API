export const GENRE_ID_MAP = {
  28: 'Action',
  12: 'Adventure',
  16: 'Animation',
  35: 'Comedy',
  80: 'Crime',
  99: 'Documentary',
  18: 'Drama',
  10751: 'Family',
  14: 'Fantasy',
  36: 'History',
  27: 'Horror',
  10402: 'Music',
  9648: 'Mystery',
  10749: 'Romance',
  878: 'Science Fiction',
  10770: 'TV Movie',
  53: 'Thriller',
  10752: 'War',
  37: 'Western',
};

export const FALLBACK_GENRES = Object.entries(GENRE_ID_MAP)
  .map(([id, name]) => ({ genre_id: Number(id), name }))
  .sort((a, b) => a.name.localeCompare(b.name));

export const LANGUAGES = [
  { code: '', label: 'All Languages' },
  { code: 'en', label: 'English' },
  { code: 'hi', label: 'Hindi' },
  { code: 'es', label: 'Spanish' },
  { code: 'fr', label: 'French' },
  { code: 'ja', label: 'Japanese' },
  { code: 'ko', label: 'Korean' },
  { code: 'zh', label: 'Chinese' },
  { code: 'de', label: 'German' },
  { code: 'it', label: 'Italian' },
  { code: 'pt', label: 'Portuguese' },
  { code: 'ru', label: 'Russian' },
  { code: 'ta', label: 'Tamil' },
  { code: 'te', label: 'Telugu' },
];

export const SORT_OPTIONS = [
  { value: 'popularity', label: 'Most Popular' },
  { value: 'rating', label: 'Top Rated' },
  { value: 'release_date', label: 'Newest First' },
  { value: 'oldest', label: 'Oldest First' },
  { value: 'title', label: 'Title (A–Z)' },
];

export const RATING_PRESETS = [
  { value: '', label: 'Any' },
  { value: '5', label: '5+' },
  { value: '6', label: '6+' },
  { value: '7', label: '7+' },
  { value: '8', label: '8+' },
  { value: '9', label: '9+' },
];

export const PLACEHOLDER_POSTER =
  "data:image/svg+xml;utf8," +
  encodeURIComponent(
    `<svg xmlns='http://www.w3.org/2000/svg' width='400' height='600' viewBox='0 0 400 600'>
      <defs>
        <linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>
          <stop offset='0%' stop-color='#171d29'/>
          <stop offset='100%' stop-color='#0d1118'/>
        </linearGradient>
      </defs>
      <rect width='400' height='600' fill='url(#g)'/>
      <rect x='150' y='230' width='100' height='80' rx='10' fill='none' stroke='#334155' stroke-width='4'/>
      <circle cx='180' cy='258' r='9' fill='#334155'/>
      <path d='M160 296 L188 268 L210 288 L224 276 L242 296 Z' fill='#334155'/>
      <text x='200' y='350' fill='#64748b' font-family='Arial, sans-serif' font-size='20' font-weight='600' text-anchor='middle'>No Poster</text>
    </svg>`
  );

export function normalizeImageUrl(url) {
  if (!url || typeof url !== 'string') return null;
  try {
    const decoded = decodeURIComponent(url).trim();
    const httpIndex = decoded.search(/https?:/i);
    if (httpIndex !== -1) {
      let candidate = decoded.substring(httpIndex);
      candidate = candidate.replace(/^(https?:)\/+/i, '$1//');
      return candidate;
    }
    return url.trim() || null;
  } catch {
    return url.trim() || null;
  }
}

export function getGenreNames(genres) {
  if (!Array.isArray(genres) || genres.length === 0) return [];
  return genres
    .map((g) => {
      if (g && typeof g === 'object') {
        if (g.name && !/^\d+$/.test(String(g.name))) return g.name;
        if (g.genre_id && GENRE_ID_MAP[g.genre_id]) return GENRE_ID_MAP[g.genre_id];
        return g.name || null;
      }
      const numeric = Number(g);
      if (!Number.isNaN(numeric) && GENRE_ID_MAP[numeric]) return GENRE_ID_MAP[numeric];
      return typeof g === 'string' ? g : null;
    })
    .filter(Boolean);
}

export function getReleaseYear(releaseDate) {
  if (!releaseDate) return 'TBA';
  const year = String(releaseDate).slice(0, 4);
  return /^\d{4}$/.test(year) ? year : 'TBA';
}

export function formatReleaseDate(releaseDate) {
  if (!releaseDate) return 'Release date unavailable';
  const parsed = new Date(`${releaseDate}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return String(releaseDate);
  return parsed.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  });
}

export function formatRating(value) {
  const num = Number(value);
  if (!Number.isFinite(num) || num <= 0) return 'N/A';
  return num.toFixed(1);
}

export function formatNumber(value) {
  const num = Number(value);
  if (!Number.isFinite(num)) return '0';
  return num.toLocaleString('en-US');
}

export function getLanguageLabel(code) {
  if (!code) return 'Unknown';
  const match = LANGUAGES.find((lang) => lang.code === code.toLowerCase());
  return match ? match.label : code.toUpperCase();
}
