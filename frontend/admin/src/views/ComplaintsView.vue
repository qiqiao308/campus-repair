<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">投诉处理</h2>
        <p class="section-sub">核实学生反馈，记录处理结果；必要时可重新开启工单。</p>
      </div>
      <span class="pill amber">{{ openCount }} 条待处理</span>
    </div>

    <div class="card mt-20">
      <div class="filter-bar">
        <el-select v-model="status" placeholder="全部状态" clearable style="width: 140px" @change="load">
          <el-option label="待处理" value="open" />
          <el-option label="已处理" value="handled" />
        </el-select>
        <button class="btn btn-ghost btn-sm" @click="load"><AppIcon name="refresh" :size="14" /> 刷新</button>
        <span class="small muted">共 {{ total }} 条投诉</span>
      </div>

      <div v-if="loading" class="empty">加载中…</div>
      <EmptyState v-else-if="!items.length" icon="alert" title="暂无投诉" text="学生提交投诉后会出现在这里" />
      <table v-else class="data mt-12">
        <thead>
          <tr>
            <th>工单编号</th>
            <th>报修位置</th>
            <th>投诉人</th>
            <th>投诉内容</th>
            <th>状态</th>
            <th>提交时间</th>
            <th style="text-align: right">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in items" :key="item.id">
            <td class="mono">{{ item.order_no }}</td>
            <td>{{ item.building }}</td>
            <td>{{ item.user_name }}</td>
            <td style="max-width: 300px">{{ item.reason }}</td>
            <td><span class="pill" :class="item.status === 'open' ? 'amber' : 'green'">{{ item.status === 'open' ? '待处理' : '已处理' }}</span></td>
            <td class="small muted">{{ formatDate(item.created_at) }}</td>
            <td style="text-align: right">
              <button v-if="item.status === 'open'" class="btn btn-primary btn-sm" @click="openHandle(item)">处理</button>
              <button v-else class="btn btn-ghost btn-sm" @click="viewResult(item)">查看结果</button>
            </td>
          </tr>
        </tbody>
      </table>

      <div v-if="total > size" class="pager">
        <el-pagination layout="prev, pager, next" :current-page="page" :page-size="size" :total="total" background @current-change="onPage" />
      </div>
    </div>

    <el-dialog v-model="dialog" title="处理投诉" width="520px">
      <template v-if="current">
        <div class="order-brief">
          <b>{{ current.order_no }} · {{ current.building }}</b>
          <p>{{ current.reason }}</p>
          <div class="small muted">{{ current.user_name }} · {{ formatDate(current.created_at) }}</div>
        </div>
        <label class="dl mt-16">处理结果</label>
        <el-input v-model="result" type="textarea" :rows="4" maxlength="500" show-word-limit placeholder="记录核实情况、处理方式与回复内容" />
        <el-checkbox v-model="reopen" class="mt-12">需要重新开启工单（回到维修中）</el-checkbox>
      </template>
      <template #footer>
        <button class="btn btn-ghost btn-sm" @click="dialog = false">取消</button>
        <button class="btn btn-primary btn-sm" :disabled="saving" @click="submit">提交处理结果</button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../utils/request'
import { formatDate } from '../utils/format'
import EmptyState from '../components/EmptyState.vue'
import AppIcon from '../components/AppIcon.vue'

const status = ref('')
const items = ref([])
const total = ref(0)
const page = ref(1)
const size = 10
const loading = ref(true)
const dialog = ref(false)
const saving = ref(false)
const current = ref(null)
const result = ref('')
const reopen = ref(false)

const openCount = computed(() => items.value.filter((item) => item.status === 'open').length)

async function load() {
  loading.value = true
  try {
    const data = await http.get('/complaints', {
      params: { status: status.value || undefined, page: page.value, size },
    })
    items.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

function onPage(value) {
  page.value = value
  load()
}

function openHandle(item) {
  current.value = item
  result.value = ''
  reopen.value = false
  dialog.value = true
}

async function submit() {
  if (result.value.trim().length < 2) return ElMessage.warning('请填写处理结果')
  saving.value = true
  try {
    await http.post(`/complaints/${current.value.id}/handle`, { result: result.value.trim(), reopen: reopen.value })
    ElMessage.success('投诉已处理')
    dialog.value = false
    await load()
  } finally {
    saving.value = false
  }
}

function viewResult(item) {
  ElMessage.info(item.handle_result || '已处理')
}

onMounted(load)
</script>

<style scoped>
.order-brief { background: #fbfaf5; border: 1px solid var(--line-soft); border-radius: 12px; padding: 14px; }
.order-brief p { font-size: 12.5px; line-height: 1.7; margin: 8px 0; }
.dl { display: block; font-size: 13px; font-weight: 600; margin-bottom: 7px; }
</style>
