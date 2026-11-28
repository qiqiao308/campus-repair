<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">维修人员</h2>
        <p class="section-sub">技能、负责范围与工作状态维护，派单时优先推荐在岗且负载较低的人员。</p>
      </div>
    </div>

    <div class="grid grid-4 mt-20">
      <StatCard label="维修人员" :value="items.length" icon="users" tone="green" hint="在册人数" />
      <StatCard label="在岗" :value="onDuty" icon="check" tone="blue" hint="可接受派单" />
      <StatCard label="在办任务" :value="activeCount" icon="wrench" tone="amber" hint="待接单 + 维修中" />
      <StatCard label="平均评分" :value="avgRating" icon="star" tone="green" hint="学生评价均值" />
    </div>

    <div v-if="loading" class="empty">加载中…</div>
    <EmptyState v-else-if="!items.length" icon="wrench" title="暂无维修人员" text="在用户管理中新增维修人员账号" />
    <div v-else class="grid grid-3 mt-16">
      <div v-for="staff in items" :key="staff.id" class="card staff-card">
        <div class="between">
          <div class="row gap-10">
            <div class="avatar">{{ staff.real_name.slice(-2) }}</div>
            <div>
              <b>{{ staff.real_name }}</b>
              <div class="small muted">@{{ staff.username }}</div>
            </div>
          </div>
          <span class="pill" :class="staff.work_status === 'on_duty' ? 'green' : staff.work_status === 'busy' ? 'amber' : 'gray'">
            {{ staff.work_status_label }}
          </span>
        </div>

        <div class="staff-meta">
          <div><label>技能</label><span>{{ staff.skill_type }}</span></div>
          <div><label>负责范围</label><span>{{ staff.service_area || '全校' }}</span></div>
          <div><label>在办任务</label><span>{{ staff.active_orders }} 单</span></div>
          <div><label>累计完成</label><span>{{ staff.completed_count }} 单</span></div>
        </div>

        <div class="rate">
          <span class="stars">
            <span v-for="n in 5" :key="n" :class="{ on: n <= Math.round(staff.rating) }">★</span>
          </span>
          <b>{{ staff.rating }}</b>
        </div>

        <button class="btn btn-ghost btn-sm btn-block mt-12" @click="openEdit(staff)">维护技能与状态</button>
      </div>
    </div>

    <el-dialog v-model="dialog" title="维护维修人员信息" width="480px">
      <div class="field">
        <label>维修技能</label>
        <el-input v-model="form.skill_type" maxlength="100" placeholder="例如：水电维修" />
      </div>
      <div class="field mt-12">
        <label>负责范围</label>
        <el-input v-model="form.service_area" maxlength="100" placeholder="例如：学生公寓6栋、学生公寓3栋" />
      </div>
      <div class="field mt-12">
        <label>工作状态</label>
        <el-select v-model="form.work_status" style="width: 100%">
          <el-option label="在岗" value="on_duty" />
          <el-option label="忙碌" value="busy" />
          <el-option label="离岗" value="off_duty" />
        </el-select>
      </div>
      <template #footer>
        <button class="btn btn-ghost btn-sm" @click="dialog = false">取消</button>
        <button class="btn btn-primary btn-sm" :disabled="saving" @click="save">保存</button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../utils/request'
import StatCard from '../components/StatCard.vue'
import EmptyState from '../components/EmptyState.vue'

const items = ref([])
const loading = ref(true)
const dialog = ref(false)
const saving = ref(false)
const editing = ref(null)
const form = reactive({ skill_type: '', service_area: '', work_status: 'on_duty' })

const onDuty = computed(() => items.value.filter((item) => item.work_status === 'on_duty').length)
const activeCount = computed(() => items.value.reduce((sum, item) => sum + item.active_orders, 0))
const avgRating = computed(() => {
  if (!items.value.length) return '—'
  return (items.value.reduce((sum, item) => sum + item.rating, 0) / items.value.length).toFixed(1)
})

async function load() {
  loading.value = true
  try {
    items.value = await http.get('/repair-staff')
  } finally {
    loading.value = false
  }
}

function openEdit(staff) {
  editing.value = staff
  Object.assign(form, {
    skill_type: staff.skill_type,
    service_area: staff.service_area || '',
    work_status: staff.work_status,
  })
  dialog.value = true
}

async function save() {
  saving.value = true
  try {
    await http.put(`/repair-staff/${editing.value.id}`, {
      skill_type: form.skill_type,
      service_area: form.service_area || null,
      work_status: form.work_status,
    })
    ElMessage.success('已更新')
    dialog.value = false
    await load()
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.staff-card { padding: 18px; }
.staff-meta { display: grid; grid-template-columns: 1fr 1fr; gap: 9px 14px; margin-top: 14px; padding: 12px; background: #fbfaf5; border-radius: 11px; }
.staff-meta label { display: block; font-size: 10.5px; color: var(--muted); }
.staff-meta span { font-size: 12px; }
.rate { display: flex; align-items: center; gap: 8px; margin-top: 12px; }
.stars { color: #ddd8ca; font-size: 13px; }
.stars .on { color: #e3a24b; }
.rate b { font-size: 13px; color: var(--brand-700); }
</style>
