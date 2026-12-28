import axios from 'axios';

/**
 * The one place the API address is configured.
 *
 * Set VITE_API_BASE_URL in frontend/.env to point at a backend on another
 * host. The default is the relative path /api, which the Vite dev server
 * proxies to the backend (see vite.config.js) and which works unchanged when
 * the built frontend is served from the same origin as the API.
 */
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 60000, // the AI chat can take a while to answer
});

/**
 * Turn an Axios failure into a message worth showing a user.
 *
 * FastAPI puts the reason in `detail`, which is either a string or, for
 * validation errors, a list of per-field problems.
 */
export const errorMessage = (error, fallback = 'Something went wrong') => {
  const detail = error?.response?.data?.detail;

  if (typeof detail === 'string') return detail;

  if (Array.isArray(detail) && detail.length > 0) {
    return detail
      .map((item) => {
        const field = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : null;
        return field ? `${field}: ${item.msg}` : item.msg;
      })
      .join('; ');
  }

  if (error?.code === 'ECONNABORTED') return 'The server took too long to respond.';
  if (error?.response) return `${fallback} (HTTP ${error.response.status})`;
  if (error?.request) return 'Could not reach the server. Is the backend running?';

  return fallback;
};

export default apiClient;
