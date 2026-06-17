import { defineStore } from 'pinia'
import { projectAPI } from '../api'

export const useProjectStore = defineStore('project', {
  state: () => ({
    projects: [],
    loading: false,
  }),
  actions: {
    async fetchProjects() {
      this.loading = true
      try {
        const { data } = await projectAPI.list()
        this.projects = data
      } finally {
        this.loading = false
      }
    },
    async createProject(form) {
      const { data } = await projectAPI.create(form)
      this.projects.unshift(data)
      return data
    },
    async deleteProject(id) {
      await projectAPI.delete(id)
      this.projects = this.projects.filter(p => p.id !== id)
    },
  },
})
