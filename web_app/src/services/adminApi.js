import { apiClient } from './apiClient';

// Live Spring Boot REST API service for SmartRobor Admin Dashboard.
// Never falls back to demo data silently; errors propagate cleanly to the UI.

function unwrap(response) {
  return response?.data?.data ?? response?.data;
}

export const liveAdminApi = {
  async login(email, password) {
    const res = await apiClient.post('/api/v1/auth/login', { email, password });
    return unwrap(res);
  },

  async getMe() {
    const res = await apiClient.get('/api/v1/auth/me');
    return unwrap(res);
  },

  async updateProfile(payload) {
    const res = await apiClient.patch('/api/v1/admin/profile', payload);
    return unwrap(res);
  },

  async changePassword(payload) {
    const res = await apiClient.post('/api/v1/admin/profile/password', payload);
    return unwrap(res);
  },

  async getDashboard(params) {
    const res = await apiClient.get('/api/v1/admin/dashboard', { params });
    return unwrap(res);
  },

  async getUsers(params) {
    const res = await apiClient.get('/api/v1/admin/users', { params });
    return unwrap(res);
  },

  async createUser(payload) {
    const res = await apiClient.post('/api/v1/admin/users', payload);
    return unwrap(res);
  },

  async updateUser(userId, payload) {
    const res = await apiClient.patch(`/api/v1/admin/users/${userId}`, payload);
    return unwrap(res);
  },

  async updateUserStatus(userId, status) {
    const res = await apiClient.patch(`/api/v1/admin/users/${userId}/status`, { accountStatus: status });
    return unwrap(res);
  },

  async getProjects(params) {
    const res = await apiClient.get('/api/v1/admin/projects', { params });
    return unwrap(res);
  },

  async getProjectDetail(projectId) {
    const res = await apiClient.get(`/api/v1/admin/projects/${projectId}`);
    return unwrap(res);
  },

  async getIdeas(params) {
    const res = await apiClient.get('/api/v1/admin/business-ideas', { params });
    return unwrap(res);
  },

  async getStores(params) {
    const res = await apiClient.get('/api/v1/admin/provider-stores', { params });
    return unwrap(res);
  },

  async reviewStore(storeId, decision, moderationNote) {
    const res = await apiClient.patch(`/api/v1/admin/provider-stores/${storeId}/review`, {
      decision,
      moderationNote,
    });
    return unwrap(res);
  },

  async getListings(params) {
    const res = await apiClient.get('/api/v1/admin/listings', { params });
    return unwrap(res);
  },

  async reviewListing(listingId, decision, moderationNote) {
    const res = await apiClient.patch(`/api/v1/admin/listings/${listingId}/review`, {
      decision,
      moderationNote,
    });
    return unwrap(res);
  },

  async getQuotations(params) {
    const res = await apiClient.get('/api/v1/admin/quotations', { params });
    return unwrap(res);
  },

  async getBenchmarks(params) {
    const res = await apiClient.get('/api/v1/admin/benchmarks', { params });
    return unwrap(res);
  },

  async createBenchmark(payload) {
    const res = await apiClient.post('/api/v1/admin/benchmarks', payload);
    return unwrap(res);
  },

  async updateBenchmark(benchmarkId, payload) {
    const res = await apiClient.patch(`/api/v1/admin/benchmarks/${benchmarkId}`, payload);
    return unwrap(res);
  },

  async getCategories() {
    const res = await apiClient.get('/api/v1/admin/categories');
    return unwrap(res);
  },

  async createCategory(payload) {
    const res = await apiClient.post('/api/v1/admin/categories', payload);
    return unwrap(res);
  },

  async updateCategory(categoryId, payload) {
    const res = await apiClient.patch(`/api/v1/admin/categories/${categoryId}`, payload);
    return unwrap(res);
  },

  async getReports(params) {
    const res = await apiClient.get('/api/v1/admin/reports', { params });
    return unwrap(res);
  },
};
