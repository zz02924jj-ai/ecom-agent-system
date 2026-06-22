import axios from 'axios';

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message = error.response?.data?.detail || error.message || '请求失败';
    console.error('API Error:', message);
    return Promise.reject(new Error(message));
  }
);

export const customerAssist = (data) =>
  api.post('/customer-assist', data).then((r) => r.data);

export const getSessionHistory = (sessionId) =>
  api.get(`/customer-assist/sessions/${sessionId}`).then((r) => r.data);

export const returnAnalysis = (data) =>
  api.post('/return-analysis', data).then((r) => r.data);

export const getReturnSummary = (startDate, endDate) =>
  api.get('/return-analysis/summary', { params: { start_date: startDate, end_date: endDate } }).then((r) => r.data);

export const naturalQuery = (query, context) =>
  api.post('/query', { query, context }).then((r) => r.data);

export const healthCheck = () =>
  api.get('/health').then((r) => r.data);

export default api;
