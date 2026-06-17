<template>
  <div class="review-workbench">
    <el-header class="header">
      <el-button text @click="$router.push(`/project/${projectId}/outline`)">
        <el-icon><ArrowLeft /></el-icon> 返回大纲
      </el-button>
      <h2>{{ reviewData.title || '加载中…' }}</h2>
      <div class="header-actions">
        <el-button type="primary" @click="approve" :loading="acting">通过</el-button>
        <el-button type="danger" @click="reject" :loading="acting">拒绝并重写</el-button>
      </div>
    </el-header>

    <el-container class="body" v-loading="loading">
      <el-main class="content-panel">
        <div class="chapter-content" v-if="!editing">
          <div v-for="(para, i) in paragraphs" :key="i"
            :class="['paragraph', { highlighted: highlightedLines.has(i + 1) }]"
          >
            {{ para }}
          </div>
        </div>
        <el-input
          v-else
          v-model="editContent"
          type="textarea"
          :rows="25"
          placeholder="编辑章节内容…"
        />
        <div class="edit-toggle">
          <el-button @click="toggleEdit" size="small" :type="editing ? 'primary' : ''">
            {{ editing ? '保存编辑' : '手动编辑' }}
          </el-button>
        </div>
      </el-main>

      <el-aside width="320px" class="review-panel">
        <el-card class="stat-card">
          <template #header><span>字数统计</span></template>
          <div class="stat-row">
            <span>实际字数</span>
            <strong>{{ reviewData.chapter?.actual_word_count || 0 }}</strong>
          </div>
          <div class="stat-row">
            <span>目标字数</span>
            <strong>{{ reviewData.target_word_count || 0 }}</strong>
          </div>
          <div class="stat-row">
            <span>偏差</span>
            <strong :style="{ color: diffColor }">
              {{ reviewData.word_count_diff > 0 ? '+' : '' }}{{ reviewData.word_count_diff || 0 }}
              ({{ reviewData.word_count_diff_pct || 0 }}%)
            </strong>
          </div>
        </el-card>

        <el-card class="review-card">
          <template #header>
            <span>AI 味儿检测</span>
            <el-tag v-if="bannedCount === 0" type="success" size="small">干净</el-tag>
            <el-tag v-else type="danger" size="small">{{ bannedCount }} 处</el-tag>
          </template>
          <div v-if="reviewData.banned_findings?.length">
            <div v-for="(f, i) in reviewData.banned_findings" :key="i" class="finding-item">
              <span class="finding-line">L{{ f.line }}</span>
              <span class="finding-reason">{{ f.reason }}</span>
              <span class="finding-text">"{{ f.text }}"</span>
            </div>
          </div>
          <div v-else class="no-findings">未检测到 AI 痕迹</div>
        </el-card>

        <el-card class="review-card" v-if="reviewData.ai_review_notes && reviewData.ai_review_notes !== '未发现问题'">
          <template #header><span>AI 编辑审读</span></template>
          <div class="ai-review-text">{{ reviewData.ai_review_notes }}</div>
        </el-card>
      </el-aside>
    </el-container>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { chapterAPI } from '../api'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const projectId = computed(() => route.params.id)
const chapterId = computed(() => route.params.chapterId)

const reviewData = ref({ chapter: {}, banned_findings: [], ai_review_notes: '' })
const loading = ref(true)
const acting = ref(false)
const editing = ref(false)
const editContent = ref('')

onMounted(async () => {
  try {
    const { data } = await chapterAPI.get(chapterId.value)
    reviewData.value = data
  } catch {
    ElMessage.error('加载章节失败')
  } finally {
    loading.value = false
  }
})

const paragraphs = computed(() => {
  const content = reviewData.value.chapter?.content || ''
  return content.split('\n').filter(p => p.trim())
})

const highlightedLines = computed(() => {
  const lines = new Set()
  if (reviewData.value.banned_findings) {
    reviewData.value.banned_findings.forEach(f => lines.add(f.line))
  }
  return lines
})

const bannedCount = computed(() => reviewData.value.banned_findings?.length || 0)

const diffColor = computed(() => {
  const pct = Math.abs(reviewData.value.word_count_diff_pct || 0)
  return pct > 20 ? '#f56c6c' : pct > 10 ? '#e6a23c' : '#67c23a'
})

async function approve() {
  acting.value = true
  try {
    await chapterAPI.approve(chapterId.value)
    ElMessage.success('章节已通过')
    router.push(`/project/${projectId.value}/outline`)
  } catch {
    ElMessage.error('操作失败')
  } finally {
    acting.value = false
  }
}

async function reject() {
  acting.value = true
  try {
    await chapterAPI.reject(chapterId.value)
    router.push(`/project/${projectId.value}/outline`)
  } catch {
    ElMessage.error('操作失败')
  } finally {
    acting.value = false
  }
}

async function toggleEdit() {
  if (editing.value) {
    try {
      await chapterAPI.updateContent(chapterId.value, { content: editContent.value })
      reviewData.value.chapter.content = editContent.value
      ElMessage.success('已保存')
    } catch {
      ElMessage.error('保存失败')
    }
    editing.value = false
  } else {
    editContent.value = reviewData.value.chapter?.content || ''
    editing.value = true
  }
}
</script>

<style scoped>
.review-workbench { max-width: 1400px; margin: 0 auto; }
.header { display: flex; justify-content: space-between; align-items: center; padding: 16px 0; }
.header-actions { display: flex; gap: 8px; }
.body { height: calc(100vh - 80px); }
.content-panel { padding: 24px; overflow-y: auto; }
.chapter-content { line-height: 2; font-size: 15px; }
.paragraph { margin-bottom: 8px; padding: 4px 8px; border-radius: 3px; }
.paragraph.highlighted { background: #fef0f0; border-left: 3px solid #f56c6c; }
.edit-toggle { margin-top: 16px; text-align: center; }
.review-panel { padding: 12px; overflow-y: auto; }
.stat-row { display: flex; justify-content: space-between; padding: 4px 0; }
.finding-item { padding: 6px 0; border-bottom: 1px solid #f5f5f5; font-size: 13px; }
.finding-line { color: #f56c6c; font-weight: 600; margin-right: 6px; }
.finding-reason { color: #e6a23c; margin-right: 6px; }
.finding-text { color: #909399; }
.no-findings { color: #67c23a; font-size: 14px; }
.ai-review-text { white-space: pre-wrap; font-size: 13px; line-height: 1.6; color: #606266; }
.review-card { margin-top: 12px; }
</style>
