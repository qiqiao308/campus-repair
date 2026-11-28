<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">位置管理</h2>
        <p class="section-sub">维护校园楼栋与楼层信息，设施与工单位置都以此为准。</p>
      </div>
      <button class="btn btn-primary" @click="openCreate"><AppIcon name="plus" :size="15" /> 新增楼栋</button>
    </div>

    <div v-if="loading" class="empty">加载中…</div>
    <EmptyState v-else-if="!items.length" icon="pin" title="暂无楼栋" text="点击右上角新增楼栋" />
    <div v-else class="grid grid-3 mt-20">
      <div v-for="item in items" :key="item.id" class="card building">
        <div class="between">
          <div class="b-icon"><AppIcon name="building" :size="20" /></div>
          <span class="tag">{{ item.campus_area || '校园' }}</span>
        </div>
        <div class="b-name">{{ item.name }}</div>
        <div class="b-meta">{{ item.floors }} 层 · {{ item.facility_count }} 个设施</div>
        <div class="b-desc">{{ item.description || '—' }}</div>
        <div class="row gap-8 mt-12">
          <button class="btn btn-ghost btn-sm" @click="openEdit(item)">编辑</button>
          <button class="btn btn-ghost btn-sm" @click="$router.push({ path: '/facilities', query: { building: item.name } })">查看设施</button>
        </div>
      </div>
    </div>

    <el-dialog v-model="dialog" :title="editing ? '编辑楼栋' : '新增楼栋'" width="480px">
      <div class="field">
        <label>楼栋名称</label>
        <el-input v-model="form.name" maxlength="64" placeholder="例如：学生公寓6栋" />
      </div>
      <div class="form-grid mt-12">
        <div class="field">
          <label>所属区域</label>
          <el-input v-model="form.campus_area" maxlength="64" placeholder="生活区 / 教学区" />
        </div>
        <div class="field">
          <label>楼层数</label>
          <el-input-number v-model="form.floors" :min="1" :max="60" style="width: 100%" />
        </div>
      </div>
      <div class="field mt-12">
        <label>说明</label>
        <el-input v-model="form.description" maxlength="200" />
      </div>
      <template #footer>
        <button class="btn btn-ghost btn-sm" @click="dialog = false">取消</button>
        <button class="btn btn-primary btn-sm" :disabled="saving" @click="save">保存</button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../utils/request'
import EmptyState from '../components/EmptyState.vue'
import AppIcon from '../components/AppIcon.vue'

const items = ref([])
const loading = ref(true)
const dialog = ref(false)
const editing = ref(null)
const saving = ref(false)
const form = reactive({ name: '', campus_area: '', floors: 6, description: '' })

async function load() {
  loading.value = true
  try {
    items.value = await http.get('/buildings')
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editing.value = null
  Object.assign(form, { name: '', campus_area: '', floors: 6, description: '' })
  dialog.value = true
}

function openEdit(item) {
  editing.value = item
  Object.assign(form, {
    name: item.name, campus_area: item.campus_area || '', floors: item.floors, description: item.description || '',
  })
  dialog.value = true
}

async function save() {
  if (!form.name.trim()) return ElMessage.warning('请填写楼栋名称')
  saving.value = true
  try {
    if (editing.value) {
      await http.put(`/buildings/${editing.value.id}`, form)
      ElMessage.success('楼栋已更新')
    } else {
      await http.post('/buildings', form)
      ElMessage.success('楼栋已新增')
    }
    dialog.value = false
    await load()
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.building { padding: 18px; }
.b-icon { width: 40px; height: 40px; border-radius: 12px; background: var(--brand-50); color: var(--brand-700); display: grid; place-items: center; }
.b-name { font-size: 16px; font-weight: 700; margin-top: 12px; }
.b-meta { font-size: 12px; color: var(--muted); margin-top: 4px; }
.b-desc { font-size: 12px; color: var(--muted-2); margin-top: 8px; min-height: 34px; line-height: 1.5; }
</style>
