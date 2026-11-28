<template>
  <div>
    <h2 class="section-title">个人中心</h2>
    <p class="section-sub">维护联系方式，方便维修人员与你取得联系。</p>

    <div class="profile-grid mt-20">
      <div class="card profile-card">
        <div class="avatar lg">{{ auth.initials }}</div>
        <div class="name">{{ user.real_name }}</div>
        <div class="small muted">@{{ user.username }}</div>
        <div class="row gap-6 mt-12" style="justify-content: center">
          <span class="pill green">{{ user.role_label }}</span>
          <span class="pill" :class="user.status === 'active' ? 'blue' : 'gray'">{{ user.status_label }}</span>
        </div>
        <div class="divider"></div>
        <div class="info-row"><span>手机号</span><b>{{ user.phone || '未填写' }}</b></div>
        <div class="info-row"><span>邮箱</span><b>{{ user.email || '未填写' }}</b></div>
        <div class="info-row"><span>注册时间</span><b>{{ formatDate(user.created_at, false) }}</b></div>
      </div>

      <div class="card">
        <div class="card-title">基本信息</div>
        <div class="form-grid mt-16">
          <div class="field">
            <label>真实姓名</label>
            <el-input v-model="form.real_name" maxlength="20" />
          </div>
          <div class="field">
            <label>手机号</label>
            <el-input v-model="form.phone" maxlength="11" placeholder="11 位手机号" />
          </div>
          <div class="field full">
            <label>邮箱</label>
            <el-input v-model="form.email" maxlength="64" placeholder="选填" />
          </div>
        </div>
        <button class="btn btn-primary mt-16" :disabled="saving" @click="saveProfile">
          {{ saving ? '保存中…' : '保存修改' }}
        </button>

        <div class="divider" style="margin: 26px 0 18px"></div>

        <div class="card-title">修改密码</div>
        <div class="form-grid mt-16">
          <div class="field full">
            <label>原密码</label>
            <el-input v-model="pwd.old_password" type="password" show-password />
          </div>
          <div class="field">
            <label>新密码</label>
            <el-input v-model="pwd.new_password" type="password" show-password placeholder="至少 6 位" />
          </div>
          <div class="field">
            <label>确认新密码</label>
            <el-input v-model="pwd.confirm" type="password" show-password />
          </div>
        </div>
        <button class="btn btn-ghost mt-16" :disabled="changing" @click="changePassword">更新密码</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../../utils/request'
import { formatDate } from '../../utils/format'
import { useAuthStore } from '../../stores/auth'

const auth = useAuthStore()
const router = useRouter()
const user = ref({ ...(auth.user || {}) })
const saving = ref(false)
const changing = ref(false)
const form = reactive({ real_name: '', phone: '', email: '' })
const pwd = reactive({ old_password: '', new_password: '', confirm: '' })

async function load() {
  user.value = await http.get('/users/me')
  auth.user = user.value
  form.real_name = user.value.real_name
  form.phone = user.value.phone || ''
  form.email = user.value.email || ''
}

async function saveProfile() {
  if (!form.real_name.trim()) return ElMessage.warning('姓名不能为空')
  if (form.phone && !/^1[3-9]\d{9}$/.test(form.phone)) return ElMessage.warning('请输入正确的手机号')
  saving.value = true
  try {
    user.value = await http.put('/users/me', {
      real_name: form.real_name.trim(),
      phone: form.phone || null,
      email: form.email || null,
    })
    auth.user = user.value
    ElMessage.success('资料已更新')
  } finally {
    saving.value = false
  }
}

async function changePassword() {
  if (pwd.new_password.length < 6) return ElMessage.warning('新密码至少 6 位')
  if (pwd.new_password !== pwd.confirm) return ElMessage.warning('两次输入的新密码不一致')
  changing.value = true
  try {
    await http.post('/users/me/password', { old_password: pwd.old_password, new_password: pwd.new_password })
    ElMessage.success('密码已修改，请重新登录')
    await auth.logout()
    router.replace('/login')
  } finally {
    changing.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.profile-grid { display: grid; grid-template-columns: 300px minmax(0, 1fr); gap: 16px; align-items: start; }
.profile-card { text-align: center; padding: 26px 20px; }
.profile-card .avatar { margin: 0 auto; }
.name { font-size: 18px; font-weight: 700; margin-top: 12px; }
.divider { height: 1px; background: var(--line-soft); margin: 18px 0; }
.info-row { display: flex; justify-content: space-between; font-size: 12.5px; padding: 7px 2px; }
.info-row span { color: var(--muted); }
@media (max-width: 900px) { .profile-grid { grid-template-columns: 1fr; } }
</style>
