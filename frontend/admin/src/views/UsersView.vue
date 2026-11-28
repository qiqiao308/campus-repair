<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">用户管理</h2>
        <p class="section-sub">学生、维修人员、客服与管理员账号的统一管理。</p>
      </div>
      <button class="btn btn-primary" @click="openCreate"><AppIcon name="plus" :size="15" /> 新增账号</button>
    </div>

    <div class="card mt-20">
      <div class="filter-bar">
        <el-input v-model="filters.keyword" placeholder="用户名 / 姓名 / 手机号" clearable style="width: 230px" @keyup.enter="search" />
        <el-select v-model="filters.role" placeholder="全部角色" clearable style="width: 140px" @change="search">
          <el-option label="学生" value="student" />
          <el-option label="维修人员" value="repairer" />
          <el-option label="客服人员" value="support" />
          <el-option label="管理员" value="admin" />
        </el-select>
        <el-select v-model="filters.status" placeholder="全部状态" clearable style="width: 120px" @change="search">
          <el-option label="正常" value="active" />
          <el-option label="已禁用" value="disabled" />
        </el-select>
        <button class="btn btn-primary btn-sm" @click="search">查询</button>
        <button class="btn btn-ghost btn-sm" @click="reset">重置</button>
        <span class="small muted">共 {{ total }} 个账号</span>
      </div>

      <div v-if="loading" class="empty">加载中…</div>
      <EmptyState v-else-if="!items.length" icon="users" title="没有匹配的账号" />
      <table v-else class="data mt-12">
        <thead>
          <tr>
            <th>账号</th>
            <th>姓名</th>
            <th>角色</th>
            <th>手机号</th>
            <th>状态</th>
            <th>创建时间</th>
            <th style="text-align: right">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="user in items" :key="user.id">
            <td class="mono">{{ user.username }}</td>
            <td class="cell-strong">{{ user.real_name }}</td>
            <td><span class="tag brand">{{ user.role_label }}</span></td>
            <td class="mono">{{ user.phone || '—' }}</td>
            <td>
              <span class="pill" :class="user.status === 'active' ? 'green' : 'gray'">{{ user.status_label }}</span>
            </td>
            <td class="small muted">{{ formatDate(user.created_at, false) }}</td>
            <td style="text-align: right">
              <div class="row gap-6" style="justify-content: flex-end">
                <button class="btn btn-ghost btn-sm" @click="openReset(user)">重置密码</button>
                <button
                  v-if="user.role !== 'admin'"
                  class="btn btn-ghost btn-sm"
                  :class="{ 'btn-danger': user.status === 'active' }"
                  @click="toggleStatus(user)"
                >
                  {{ user.status === 'active' ? '停用' : '启用' }}
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>

      <div v-if="total > size" class="pager">
        <el-pagination layout="total, prev, pager, next" :current-page="page" :page-size="size" :total="total" background @current-change="onPage" />
      </div>
    </div>

    <el-dialog v-model="dialog" title="新增账号" width="540px">
      <div class="form-grid">
        <div class="field">
          <label>账号</label>
          <el-input v-model="form.username" placeholder="4-20 位字母数字或下划线" />
        </div>
        <div class="field">
          <label>姓名</label>
          <el-input v-model="form.real_name" />
        </div>
        <div class="field">
          <label>手机号</label>
          <el-input v-model="form.phone" maxlength="11" />
        </div>
        <div class="field">
          <label>角色</label>
          <el-select v-model="form.role" style="width: 100%">
            <el-option label="维修人员" value="repairer" />
            <el-option label="客服人员" value="support" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </div>
        <div v-if="form.role === 'repairer'" class="field">
          <label>维修技能</label>
          <el-input v-model="form.skill_type" placeholder="例如：水电维修" />
        </div>
        <div v-if="form.role === 'repairer'" class="field">
          <label>负责范围</label>
          <el-input v-model="form.service_area" placeholder="例如：学生公寓6栋" />
        </div>
        <div class="field full">
          <label>初始密码</label>
          <el-input v-model="form.password" placeholder="至少 6 位，首次登录后请提醒本人修改" />
        </div>
      </div>
      <template #footer>
        <button class="btn btn-ghost btn-sm" @click="dialog = false">取消</button>
        <button class="btn btn-primary btn-sm" :disabled="saving" @click="save">创建</button>
      </template>
    </el-dialog>

    <el-dialog v-model="resetDialog" title="重置密码" width="420px">
      <div class="field">
        <label>账号</label>
        <el-input :model-value="resetUser?.username" disabled />
      </div>
      <div class="field mt-12">
        <label>新密码</label>
        <el-input v-model="newPassword" placeholder="至少 6 位" />
      </div>
      <template #footer>
        <button class="btn btn-ghost btn-sm" @click="resetDialog = false">取消</button>
        <button class="btn btn-primary btn-sm" @click="submitReset">确认重置</button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../utils/request'
import { formatDate } from '../utils/format'
import EmptyState from '../components/EmptyState.vue'
import AppIcon from '../components/AppIcon.vue'

const filters = reactive({ keyword: '', role: '', status: '' })
const items = ref([])
const total = ref(0)
const page = ref(1)
const size = 10
const loading = ref(true)
const dialog = ref(false)
const saving = ref(false)
const resetDialog = ref(false)
const resetUser = ref(null)
const newPassword = ref('')
const form = reactive({ username: '', real_name: '', phone: '', role: 'repairer', skill_type: '', service_area: '', password: '' })

async function load() {
  loading.value = true
  try {
    const data = await http.get('/users', {
      params: {
        keyword: filters.keyword || undefined,
        role: filters.role || undefined,
        status: filters.status || undefined,
        page: page.value,
        size,
      },
    })
    items.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  load()
}

function reset() {
  Object.assign(filters, { keyword: '', role: '', status: '' })
  search()
}

function onPage(value) {
  page.value = value
  load()
}

function openCreate() {
  Object.assign(form, {
    username: '', real_name: '', phone: '', role: 'repairer', skill_type: '', service_area: '',
    password: '123456',
  })
  dialog.value = true
}

async function save() {
  if (!form.username || !form.real_name || !form.password) return ElMessage.warning('请完整性填写账号、姓名与密码')
  saving.value = true
  try {
    await http.post('/users', {
      username: form.username,
      real_name: form.real_name,
      phone: form.phone || null,
      role: form.role,
      password: form.password,
      skill_type: form.skill_type || null,
      service_area: form.service_area || null,
    })
    ElMessage.success('账号已创建')
    dialog.value = false
    await load()
  } finally {
    saving.value = false
  }
}

async function toggleStatus(user) {
  const target = user.status === 'active' ? 'disabled' : 'active'
  try {
    await ElMessageBox.confirm(
      target === 'disabled' ? `确定停用 ${user.real_name} 的账号吗？` : `确定启用 ${user.real_name} 的账号吗？`,
      '账号状态',
      { type: 'warning' },
    )
  } catch {
    return
  }
  await http.put(`/users/${user.id}/status`, { status: target })
  ElMessage.success('状态已更新')
  await load()
}

function openReset(user) {
  resetUser.value = user
  newPassword.value = ''
  resetDialog.value = true
}

async function submitReset() {
  if (newPassword.value.length < 6) return ElMessage.warning('新密码至少 6 位')
  await http.post(`/users/${resetUser.value.id}/reset-password`, { new_password: newPassword.value })
  ElMessage.success('密码已重置')
  resetDialog.value = false
}

onMounted(load)
</script>
