import axios from 'axios';

// In production, use the injected VITE_API_URL.
// In development, leave baseURL empty so that requests are sent relative to the current origin
// and proxied to the backend via Vite's proxy configuration in vite.config.js.
const baseURL = import.meta.env.VITE_API_URL || '';

const api = axios.create({
  baseURL,
});

export default api;

