import axios from 'axios';

// In production, use the injected VITE_API_URL.
// In development, leave baseURL empty so that requests are sent relative to the current origin
// and proxied to the backend via Vite's proxy configuration in vite.config.js.
const baseURL = import.meta.env.VITE_API_URL || '';

const api = axios.create({
  baseURL,
});

// Automatically inject Authorization token if it exists in localStorage
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

export default api;
