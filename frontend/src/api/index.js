import axios from 'axios'

const api = axios.create({ baseURL: '/api/v1' })

export const projectAPI = {
  list: () => api.get('/projects'),
  create: (data) => api.post('/projects', data),
  get: (id) => api.get(`/projects/${id}`),
  update: (id, data) => api.put(`/projects/${id}`, data),
  delete: (id) => api.delete(`/projects/${id}`),
  getSettings: (id) => api.get(`/projects/${id}/settings`),
  updateSettings: (id, data) => api.put(`/projects/${id}/settings`, data),
  exportProject: (id, fmt = 'txt') => api.get(`/projects/${id}/export`, { params: { format: fmt }, responseType: 'text' }),
}

export const outlineAPI = {
  getTree: (projectId) => api.get(`/projects/${projectId}/outline`),
  addNode: (projectId, data) => api.post(`/projects/${projectId}/outline`, data),
  updateNode: (nodeId, data) => api.put(`/outline/${nodeId}`, data),
  deleteNode: (nodeId) => api.delete(`/outline/${nodeId}`),
  reorder: (data) => api.put('/outline/reorder', data),
  suggest: (projectId, data) => api.post(`/projects/${projectId}/outline/suggest`, data),
}

export const chapterAPI = {
  generate: (outlineNodeId) => api.post(`/chapters/generate/${outlineNodeId}`),
  get: (chapterId) => api.get(`/chapters/${chapterId}`),
  approve: (chapterId) => api.post(`/chapters/${chapterId}/approve`),
  reject: (chapterId) => api.post(`/chapters/${chapterId}/reject`),
  updateContent: (chapterId, data) => api.put(`/chapters/${chapterId}/content`, data),
  getLogs: (chapterId) => api.get(`/chapters/${chapterId}/logs`),
}

export const styleAPI = {
  list: (projectId) => api.get(`/projects/${projectId}/styles`),
  create: (projectId, data) => api.post(`/projects/${projectId}/styles`, data),
  update: (styleId, data) => api.put(`/styles/${styleId}`, data),
  getPresets: () => api.get('/styles/presets'),
}
