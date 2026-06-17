<template>
  <div class="outline-editor">
    <el-header class="header">
      <el-button text @click="$router.push('/')">
        <el-icon><ArrowLeft /></el-icon> 返回
      </el-button>
      <h2>{{ project?.name || '加载中…' }}</h2>
      <div class="header-actions">
        <el-button @click="suggestOutline" :loading="suggestLoading">
          <el-icon><MagicStick /></el-icon> AI 建议大纲
        </el-button>
        <el-button @click="$router.push(`/project/${projectId}/settings`)">
          <el-icon><Setting /></el-icon> 设置
        </el-button>
      </div>
    </el-header>

    <el-container class="body">
      <el-aside width="350px" class="tree-panel">
        <el-tree
          :data="treeData"
          node-key="id"
          default-expand-all
          :props="{ label: 'title', children: 'children' }"
          @node-click="selectNode"
          draggable
          @node-drop="handleDrop"
        >
          <template #default="{ data }">
            <span class="tree-node">
              <el-tag :type="levelTag(data.level)" size="small" effect="plain">
                {{ levelText(data.level) }}
              </el-tag>
              <span class="node-title">{{ data.title }}</span>
              <el-tag
                v-if="data.chapter_status"
                :type="statusTag(data.chapter_status)"
                size="small"
                class="status-tag"
              >
                {{ statusText(data.chapter_status) }}
              </el-tag>
            </span>
          </template>
        </el-tree>
        <div class="tree-actions">
          <el-button-group>
            <el-button size="small" @click="addNode('volume')" :disabled="!projectId">+ 卷</el-button>
            <el-button size="small" @click="addNode('chapter')" :disabled="!selectedNode || selectedNode.level === 'section'">+ 章</el-button>
            <el-button size="small" @click="addNode('section')" :disabled="!selectedNode || selectedNode.level === 'volume'">+ 节</el-button>
          </el-button-group>
          <el-button
            v-if="selectedNode"
            size="small"
            type="danger"
            text
            @click="deleteNode"
          >
            <el-icon><Delete /></el-icon>
          </el-button>
        </div>
      </el-aside>

      <el-main class="edit-panel" v-if="selectedNode">
        <el-form label-width="100px">
          <el-form-item label="标题">
            <el-input v-model="editForm.title" />
          </el-form-item>
          <el-form-item label="摘要">
            <el-input v-model="editForm.summary" type="textarea" :rows="3" />
          </el-form-item>
          <el-form-item label="目标字数" v-if="selectedNode.level === 'section'">
            <el-input-number v-model="editForm.target_word_count" :min="500" :max="10000" :step="500" />
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="editForm.notes" type="textarea" :rows="2" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="saveNode">保存</el-button>
            <el-button
              v-if="selectedNode.level === 'chapter'"
              type="success"
              @click="generateChapter"
              :loading="generating"
            >
              生成此章
            </el-button>
          </el-form-item>
        </el-form>
      </el-main>
      <el-main class="edit-panel" v-else>
        <el-empty description="选择左侧大纲节点进行编辑" />
      </el-main>
    </el-container>

    <!-- AI Suggest Dialog -->
    <el-dialog v-model="suggestDialogVisible" title="AI 建议大纲" width="700px">
      <el-form :model="suggestForm" label-width="100px">
        <el-form-item label="卷数">
          <el-input-number v-model="suggestForm.volume_count" :min="1" :max="10" />
        </el-form-item>
        <el-form-item label="每卷章数">
          <el-input-number v-model="suggestForm.chapters_per_volume" :min="3" :max="30" />
        </el-form-item>
      </el-form>
      <div v-if="suggestResult" class="suggest-result">
        <pre>{{ suggestResult }}</pre>
        <el-button type="primary" @click="applySuggestion">应用此大纲</el-button>
      </div>
      <template #footer>
        <el-button @click="suggestDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="doSuggest" :disabled="!project?.description">生成建议</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { projectAPI, outlineAPI, chapterAPI } from '../api'
import { ElMessage, ElMessageBox } from 'element-plus'

const route = useRoute()
const router = useRouter()
const projectId = computed(() => route.params.id)
const project = ref(null)
const treeData = ref([])
const selectedNode = ref(null)
const editForm = ref({ title: '', summary: '', target_word_count: 3000, notes: '' })
const generating = ref(false)
const suggestLoading = ref(false)
const suggestDialogVisible = ref(false)
const suggestForm = ref({ volume_count: 3, chapters_per_volume: 10, description: '', genre: '' })
const suggestResult = ref('')

onMounted(async () => {
  const { data } = await projectAPI.get(projectId.value)
  project.value = data
  await loadTree()
})

async function loadTree() {
  const { data } = await outlineAPI.getTree(projectId.value)
  treeData.value = data
}

function selectNode(node) {
  selectedNode.value = node
  editForm.value = {
    title: node.title,
    summary: node.summary,
    target_word_count: node.target_word_count,
    notes: node.notes,
  }
}

async function addNode(level) {
  if (!selectedNode.value && level !== 'volume') return
  let parentId = null
  if (level === 'chapter') {
    if (selectedNode.value.level === 'chapter') {
      parentId = selectedNode.value.parent_id
    } else {
      parentId = selectedNode.value.id
    }
  } else if (level === 'section') {
    parentId = selectedNode.value.id
  }
  try {
    await outlineAPI.addNode(projectId.value, {
      project_id: projectId.value,
      parent_id: parentId,
      level,
      title: level === 'volume' ? '新卷' : level === 'chapter' ? '新章' : '新节',
      summary: '',
      target_word_count: level === 'section' ? 1000 : 3000,
    })
    await loadTree()
    ElMessage.success('节点已添加')
  } catch {
    ElMessage.error('添加失败')
  }
}

async function saveNode() {
  try {
    await outlineAPI.updateNode(selectedNode.value.id, editForm.value)
    await loadTree()
    ElMessage.success('已保存')
  } catch {
    ElMessage.error('保存失败')
  }
}

async function deleteNode() {
  try {
    await ElMessageBox.confirm('删除此节点将同时删除其所有子节点和已生成的章节内容，确定？', '警告', {
      confirmButtonText: '确定删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await outlineAPI.deleteNode(selectedNode.value.id)
    selectedNode.value = null
    await loadTree()
    ElMessage.success('已删除')
  } catch { /* cancelled */ }
}

async function generateChapter() {
  generating.value = true
  try {
    const { data } = await chapterAPI.generate(selectedNode.value.id)
    if (data.auto_approved) {
      ElMessage.success('章节已自动生成并通过')
    } else {
      ElMessage.success('章节生成完毕，请在审核工作台中查看')
    }
    await loadTree()
    if (!data.auto_approved) {
      const { data: chapterData } = await chapterAPI.get(data.chapter_id)
      if (chapterData?.chapter?.id) {
        router.push(`/project/${projectId.value}/review/${chapterData.chapter.id}`)
      }
    }
  } catch (e) {
    ElMessage.error('生成失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    generating.value = false
  }
}

async function suggestOutline() {
  suggestDialogVisible.value = true
  suggestForm.value.description = project.value?.description || ''
  suggestForm.value.genre = project.value?.genre || ''
}

async function doSuggest() {
  suggestLoading.value = true
  try {
    const { data } = await outlineAPI.suggest(projectId.value, {
      description: suggestForm.value.description || project.value?.description,
      genre: suggestForm.value.genre || project.value?.genre,
      volume_count: suggestForm.value.volume_count,
      chapters_per_volume: suggestForm.value.chapters_per_volume,
    })
    suggestResult.value = data.suggestion
  } catch {
    ElMessage.error('生成建议失败')
  } finally {
    suggestLoading.value = false
  }
}

async function applySuggestion() {
  try {
    let jsonStr = suggestResult.value
    jsonStr = jsonStr.replace(/```json\n?/g, '').replace(/```\n?/g, '').trim()
    const outlineJson = JSON.parse(jsonStr)
    await importOutline(outlineJson)
    suggestDialogVisible.value = false
    await loadTree()
    ElMessage.success('大纲已导入')
  } catch {
    ElMessage.error('解析大纲JSON失败，请检查AI返回内容')
  }
}

async function importOutline(nodes, parentId = null) {
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i]
    const { data: created } = await outlineAPI.addNode(projectId.value, {
      project_id: projectId.value,
      parent_id: parentId,
      level: n.level,
      title: n.title,
      summary: n.summary || '',
      target_word_count: n.target_word_count || 1000,
    })
    if (n.children && n.children.length > 0) {
      await importOutline(n.children, created.id)
    }
  }
}

function handleDrop(draggingNode, dropNode, dropType) {
  // Basic reorder - in production would call outlineAPI.reorder()
}

function levelTag(l) { return l === 'volume' ? '' : l === 'chapter' ? 'warning' : 'info' }
function levelText(l) { return l === 'volume' ? '卷' : l === 'chapter' ? '章' : '节' }
function statusTag(s) {
  return s === 'approved' ? 'success' : s === 'in_review' ? 'warning' : s === 'drafting' ? '' : 'info'
}
function statusText(s) {
  return s === 'planned' ? '待生成' : s === 'drafting' ? '生成中' : s === 'in_review' ? '待审核' : s === 'approved' ? '已通过' : '已驳回'
}
</script>

<style scoped>
.outline-editor { max-width: 1400px; margin: 0 auto; }
.header { display: flex; justify-content: space-between; align-items: center; padding: 16px 0; }
.body { height: calc(100vh - 100px); }
.tree-panel { border-right: 1px solid #eee; padding: 12px; overflow-y: auto; }
.tree-node { display: flex; align-items: center; gap: 6px; flex: 1; }
.node-title { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tree-actions { margin-top: 12px; display: flex; justify-content: space-between; }
.edit-panel { padding: 24px; }
.suggest-result { margin-top: 16px; }
.suggest-result pre { max-height: 300px; overflow-y: auto; background: #f5f5f5; padding: 12px; border-radius: 4px; font-size: 13px; white-space: pre-wrap; }
.header-actions { display: flex; gap: 8px; }
</style>
