<template>
  <div class="dashboard">
    <el-header class="header">
      <h1>我的作品</h1>
      <el-button type="primary" @click="showCreateDialog = true">
        <el-icon><Plus /></el-icon> 新项目
      </el-button>
    </el-header>

    <el-main>
      <div class="project-grid" v-loading="store.loading">
        <el-card
          v-for="p in store.projects"
          :key="p.id"
          class="project-card"
          shadow="hover"
        >
          <template #header>
            <div class="card-header">
              <span class="card-title" @click="$router.push(`/project/${p.id}/outline`)">{{ p.name }}</span>
              <el-tag size="small">{{ p.genre || '未分类' }}</el-tag>
            </div>
          </template>
          <div class="card-body" @click="$router.push(`/project/${p.id}/outline`)">
            <div class="progress-row">
              <span>进度: {{ p.approved_chapters }}/{{ p.total_chapters }} 章</span>
              <el-progress
                :percentage="p.total_chapters ? Math.round(p.approved_chapters / p.total_chapters * 100) : 0"
                :stroke-width="8"
              />
            </div>
            <div class="card-footer">
              <el-tag :type="statusType(p.status)">{{ statusText(p.status) }}</el-tag>
              <span class="date">{{ new Date(p.created_at).toLocaleDateString() }}</span>
            </div>
          </div>
          <div class="card-actions">
            <el-button size="small" text type="danger" @click.stop="confirmDelete(p)">
              <el-icon><Delete /></el-icon> 删除
            </el-button>
          </div>
        </el-card>

        <div v-if="!store.loading && store.projects.length === 0" class="empty">
          <el-empty description="还没有作品，点击右上角「新项目」开始创作" />
        </div>
      </div>
    </el-main>

    <el-dialog v-model="showCreateDialog" title="创建新项目" width="500px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="书名">
          <el-input v-model="form.name" placeholder="给你的作品起个名字" />
        </el-form-item>
        <el-form-item label="题材">
          <el-select v-model="form.genre" placeholder="选择题材" style="width: 100%">
            <el-option label="玄幻" value="玄幻" />
            <el-option label="都市" value="都市" />
            <el-option label="科幻" value="科幻" />
            <el-option label="悬疑" value="悬疑" />
            <el-option label="言情" value="言情" />
            <el-option label="系统/穿越" value="系统/穿越" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="笔名">
          <el-input v-model="form.pen_name" placeholder="作者笔名" />
        </el-form-item>
        <el-form-item label="故事描述">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="4"
            placeholder="用几句话描述你想写一个什么样的故事…"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="create" :disabled="!form.name">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useProjectStore } from '../stores/project'
import { ElMessage, ElMessageBox } from 'element-plus'

const router = useRouter()
const store = useProjectStore()
const showCreateDialog = ref(false)
const form = ref({ name: '', genre: '', description: '', pen_name: '佚名' })

onMounted(() => store.fetchProjects())

async function create() {
  try {
    const project = await store.createProject(form.value)
    showCreateDialog.value = false
    form.value = { name: '', genre: '', description: '', pen_name: '佚名' }
    router.push(`/project/${project.id}/outline`)
  } catch {
    ElMessage.error('创建失败')
  }
}

async function confirmDelete(project) {
  try {
    await ElMessageBox.confirm(
      `确定要删除「${project.name}」吗？所有大纲和已生成的章节内容将被永久删除。`,
      '删除项目',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'error' }
    )
    await store.deleteProject(project.id)
    ElMessage.success('已删除')
  } catch { /* user cancelled or error */ }
}

function statusType(s) {
  return s === 'writing' ? 'warning' : s === 'completed' ? 'success' : 'info'
}
function statusText(s) {
  return s === 'planning' ? '规划中' : s === 'writing' ? '连载中' : '已完结'
}
</script>

<style scoped>
.dashboard { max-width: 1200px; margin: 0 auto; }
.header { display: flex; justify-content: space-between; align-items: center; padding: 24px 0; }
.project-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 20px; }
.project-card { cursor: pointer; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.card-title { font-weight: 600; font-size: 16px; }
.card-footer { display: flex; justify-content: space-between; align-items: center; margin-top: 12px; }
.card-actions { display: flex; justify-content: flex-end; padding: 4px 0 0; border-top: 1px solid #f0f0f0; margin-top: 8px; }
.date { color: #999; font-size: 13px; }
.empty { grid-column: 1 / -1; }
</style>
