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
  suggestStream: (projectId, data, onChunk, onDone, onError) => {
    const url = `/api/v1/projects/${projectId}/outline/suggest/stream`
    return fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }).then(async (resp) => {
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
      const reader = resp.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const event = JSON.parse(line.slice(6))
              if (event.type === 'chunk') onChunk(event.text)
              else if (event.type === 'done') onDone(event)
              else if (event.type === 'error') onError(new Error(event.message))
            } catch {}
          }
        }
      }
    })
  },
}

export const chapterAPI = {
  generate: (outlineNodeId) => api.post(`/chapters/generate/${outlineNodeId}`),
  generateStream: (outlineNodeId, onChunk, onDone, onError) => {
    const url = `/api/v1/chapters/generate/${outlineNodeId}/stream`
    return fetch(url, { method: 'POST' }).then(async (resp) => {
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
      const reader = resp.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const event = JSON.parse(line.slice(6))
              if (event.type === 'chunk') onChunk(event.text)
              else if (event.type === 'done') onDone(event)
              else if (event.type === 'review') onChunk(null, event)
              else if (event.type === 'stage') onChunk(null, { stage: event.stage })
              else if (event.type === 'error') onError(new Error(event.message))
            } catch {}
          }
        }
      }
    })
  },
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

export const settingsAPI = {
  getModel: () => api.get('/settings/model'),
  updateModel: (data) => api.put('/settings/model', data),
}
