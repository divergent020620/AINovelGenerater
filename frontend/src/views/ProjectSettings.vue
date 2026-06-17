<template>
  <div class="project-settings">
    <el-header class="header">
      <el-button text @click="$router.push(`/project/${projectId}/outline`)">
        <el-icon><ArrowLeft /></el-icon> 返回大纲
      </el-button>
      <h2>项目设置</h2>
    </el-header>

    <el-main class="body">
      <el-card class="section">
        <template #header><span>基本信息</span></template>
        <el-form :model="projectForm" label-width="100px" v-loading="loading">
          <el-form-item label="书名">
            <el-input v-model="projectForm.name" />
          </el-form-item>
          <el-form-item label="笔名">
            <el-input v-model="projectForm.pen_name" />
          </el-form-item>
          <el-form-item label="题材">
            <el-input v-model="projectForm.genre" />
          </el-form-item>
          <el-form-item label="描述">
            <el-input v-model="projectForm.description" type="textarea" :rows="3" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="saveProject">保存</el-button>
          </el-form-item>
        </el-form>
      </el-card>

      <el-card class="section">
        <template #header><span>风格配置</span></template>
        <div v-if="styles.length === 0" class="empty-styles">暂无风格配置，创建一个吧</div>
        <div v-for="s in styles" :key="s.id" class="style-item">
          <div class="style-info">
            <strong>{{ s.name }}</strong>
            <el-tag v-if="s.is_default" type="success" size="small">默认</el-tag>
          </div>
          <el-button size="small" @click="editStyle(s)">编辑</el-button>
        </div>
        <div class="style-actions">
          <el-button @click="showCreateStyleDialog">+ 新建风格</el-button>
          <el-button @click="loadPresets">加载预设模板</el-button>
        </div>
      </el-card>

      <el-card class="section">
        <template #header><span>模型参数</span></template>
        <el-form :model="modelForm" label-width="180px" v-loading="modelLoading">
          <el-divider content-position="left">创作（草稿生成）</el-divider>
          <el-form-item label="温度 Temperature">
            <el-slider v-model="modelForm.draft_temperature" :min="0" :max="2" :step="0.1" show-input />
          </el-form-item>
          <el-form-item label="最大输出 Token">
            <el-input-number v-model="modelForm.draft_max_tokens" :min="512" :max="8192" :step="512" />
          </el-form-item>
          <el-form-item label="Top P">
            <el-slider v-model="modelForm.draft_top_p" :min="0" :max="1" :step="0.05" show-input />
          </el-form-item>
          <el-form-item label="重复惩罚">
            <el-slider v-model="modelForm.draft_frequency_penalty" :min="0" :max="2" :step="0.1" show-input />
          </el-form-item>
          <el-divider content-position="left">审查/编辑</el-divider>
          <el-form-item label="温度 Temperature">
            <el-slider v-model="modelForm.review_temperature" :min="0" :max="2" :step="0.1" show-input />
          </el-form-item>
          <el-form-item label="最大输出 Token">
            <el-input-number v-model="modelForm.review_max_tokens" :min="256" :max="4096" :step="256" />
          </el-form-item>
          <el-divider content-position="left">大纲建议</el-divider>
          <el-form-item label="温度 Temperature">
            <el-slider v-model="modelForm.suggest_temperature" :min="0" :max="2" :step="0.1" show-input />
          </el-form-item>
          <el-form-item label="最大输出 Token">
            <el-input-number v-model="modelForm.suggest_max_tokens" :min="512" :max="8192" :step="512" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="saveModel">保存参数</el-button>
            <el-button @click="loadModel">重置</el-button>
          </el-form-item>
        </el-form>
      </el-card>

      <el-card class="section">
        <template #header><span>导出</span></template>
        <el-button @click="exportProject('txt')">导出 TXT</el-button>
        <el-button @click="exportProject('md')">导出 Markdown</el-button>
      </el-card>
    </el-main>

    <!-- Style Edit/Create Dialog -->
    <el-dialog v-model="showStyleDialog" :title="editingStyleId ? '编辑风格' : '新建风格'" width="600px">
      <el-form :model="styleForm" label-width="100px">
        <el-form-item label="名称">
          <el-input v-model="styleForm.name" />
        </el-form-item>
        <el-form-item label="设为默认">
          <el-switch v-model="styleForm.is_default" />
        </el-form-item>
        <el-form-item label="文风基调">
          <el-input v-model="styleForm.rules_json.tone" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="对话规则">
          <el-input v-model="styleForm.rules_json.dialogue_rules" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="句式规则">
          <el-input v-model="styleForm.rules_json.sentence_rules" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="额外指令">
          <el-input v-model="styleForm.rules_json.custom_instructions" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showStyleDialog = false">取消</el-button>
        <el-button type="primary" @click="saveStyle">保存</el-button>
      </template>
    </el-dialog>

    <!-- Presets Dialog -->
    <el-dialog v-model="presetDialogVisible" title="选择预设模板" width="500px">
      <div v-for="p in presets" :key="p.id" class="preset-item" @click="applyPreset(p)">
        <strong>{{ p.name }}</strong>
        <p>{{ p.rules?.tone || '' }}</p>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { projectAPI, styleAPI, settingsAPI } from '../api'
import { ElMessage } from 'element-plus'

const route = useRoute()
const projectId = computed(() => route.params.id)

const loading = ref(true)
const modelLoading = ref(true)
const projectForm = ref({ name: '', pen_name: '', genre: '', description: '' })
const modelForm = ref({
  draft_temperature: 0.8, draft_max_tokens: 4096, draft_top_p: 0.95, draft_frequency_penalty: 0.1,
  review_temperature: 0.3, review_max_tokens: 1024,
  suggest_temperature: 0.7, suggest_max_tokens: 4096,
})
const styles = ref([])
const presets = ref([])
const showStyleDialog = ref(false)
const presetDialogVisible = ref(false)
const editingStyleId = ref(null)
const styleForm = ref({
  name: '', is_default: false,
  rules_json: { tone: '', dialogue_rules: '', sentence_rules: '', custom_instructions: '', banned_patterns_enabled: true, banned_patterns: [] },
})

onMounted(async () => {
  const [projRes, styleRes, modelRes] = await Promise.all([
    projectAPI.get(projectId.value),
    styleAPI.list(projectId.value),
    settingsAPI.getModel().catch(() => ({ data: modelForm.value })),
  ])
  projectForm.value = {
    name: projRes.data.name, pen_name: projRes.data.pen_name,
    genre: projRes.data.genre, description: projRes.data.description,
  }
  styles.value = styleRes.data
  if (modelRes.data) modelForm.value = modelRes.data
  loading.value = false
  modelLoading.value = false
})

async function loadModel() {
  modelLoading.value = true
  try {
    const { data } = await settingsAPI.getModel()
    modelForm.value = data
  } catch { ElMessage.error('加载失败') }
  modelLoading.value = false
}

async function saveModel() {
  try {
    await settingsAPI.updateModel(modelForm.value)
    ElMessage.success('已保存，重启后端后生效')
  } catch { ElMessage.error('保存失败') }
}

async function saveProject() {
  await projectAPI.update(projectId.value, projectForm.value)
  ElMessage.success('已保存')
}

function showCreateStyleDialog() {
  editingStyleId.value = null
  styleForm.value = {
    name: '', is_default: false,
    rules_json: { tone: '', dialogue_rules: '', sentence_rules: '', custom_instructions: '', banned_patterns_enabled: true, banned_patterns: [] },
  }
  showStyleDialog.value = true
}

async function saveStyle() {
  try {
    if (editingStyleId.value) {
      await styleAPI.update(editingStyleId.value, styleForm.value)
    } else {
      await styleAPI.create(projectId.value, styleForm.value)
    }
    showStyleDialog.value = false
    const { data } = await styleAPI.list(projectId.value)
    styles.value = data
    ElMessage.success('已保存')
  } catch {
    ElMessage.error('保存失败')
  }
}

function editStyle(s) {
  editingStyleId.value = s.id
  const rules = typeof s.rules_json === 'string' ? JSON.parse(s.rules_json) : (s.rules_json || {})
  styleForm.value = {
    name: s.name,
    is_default: s.is_default,
    rules_json: {
      tone: rules.tone || '',
      dialogue_rules: rules.dialogue_rules || '',
      sentence_rules: rules.sentence_rules || '',
      custom_instructions: rules.custom_instructions || '',
      banned_patterns_enabled: rules.banned_patterns_enabled !== false,
      banned_patterns: rules.banned_patterns || [],
    },
  }
  showStyleDialog.value = true
}

async function loadPresets() {
  const { data } = await styleAPI.getPresets()
  presets.value = data
  presetDialogVisible.value = true
}

async function applyPreset(p) {
  await styleAPI.create(projectId.value, {
    name: p.name,
    rules_json: p.rules,
    is_default: styles.value.length === 0,
  })
  presetDialogVisible.value = false
  const { data } = await styleAPI.list(projectId.value)
  styles.value = data
  ElMessage.success('预设模板已加载')
}

async function exportProject(fmt) {
  const { data } = await projectAPI.exportProject(projectId.value, fmt)
  const blob = new Blob([data], { type: 'text/plain' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${projectForm.value.name || 'novel'}.${fmt}`
  a.click()
  URL.revokeObjectURL(url)
}
</script>

<style scoped>
.project-settings { max-width: 800px; margin: 0 auto; }
.header { display: flex; align-items: center; gap: 16px; padding: 16px 0; }
.body { padding: 0; }
.section { margin-bottom: 20px; }
.style-item { display: flex; justify-content: space-between; align-items: center; padding: 8px 0; border-bottom: 1px solid #f5f5f5; }
.style-info { display: flex; gap: 8px; align-items: center; }
.style-actions { margin-top: 12px; display: flex; gap: 8px; }
.empty-styles { color: #999; padding: 12px 0; }
.preset-item { padding: 12px; border-bottom: 1px solid #f5f5f5; cursor: pointer; }
.preset-item:hover { background: #f5f7fa; }
.preset-item p { margin: 4px 0 0; font-size: 13px; color: #666; }
</style>
