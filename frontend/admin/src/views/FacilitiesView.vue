<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">校园设施</h2>
        <p class="section-sub">维护设施台账、位置与状态，报修时可直接关联。</p>
      </div>
      <button class="btn btn-primary" @click="openCreate"><AppIcon name="plus" :size="15" /> 新增设施</button>
    </div>

    <div class="card mt-20">
      <div class="filter-bar">
        <el-input v-model="filters.keyword" placeholder="设施名称 / 位置" clearable style="width: 210px" @keyup.enter="search" />
        <el-select v-model="filters.building" placeholder="全部楼栋" clearable style="width: 150px" @change="search">
          <el-option v-for="item in buildings" :key="item" :label="item" :value="item" />
        </el-select>
        <el-select v-model="filters.category" placeholder="全部分类" clearable style="width: 140px" @change="search">
          <el-option v-for="item in categories" :key="item" :label="item" :value="item" />
        </el-select>
        <el-select v-model="filters.status" placeholder="全部状态" clearable style="width: 120px" @change="search">
          <el-option label="正常" value="normal" />
          <el-option label="维修中" value="maintenance" />
          <el-option label="停用" value="disabled" />
        </el-select>
        <button class="btn btn-primary btn-sm" @click="search">查询</button>
        <button class="btn btn-ghost btn-sm" @click="reset">重置</button>
        <span class="small muted">共 {{ total }} 个设施</span>
      </div>

      <div v-if="loading" class="empty">加载中…</div>
      <EmptyState v-else-if="!items.length" icon="building" title="没有设施" text="点击右上角新增设施" />
      <table v-else class="data mt-12">
        <thead>
          <tr>
            <th>设施名称</th>
            <th>分类</th>
            <th>位置</th>
            <th>楼层</th>
            <th>状态</th>
            <th>备注</th>
            <th style="text-align: right">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in items" :key="item.id">
            <td class="cell-strong">{{ item.facility_name }}</td>
            <td><span class="tag">{{ item.category }}</span></td>
            <td>{{ item.building }} · {{ item.location }}</td>
            <td>{{ item.floor }} 层</td>
            <td>
              <span class="pill" :class="item.status === 'normal' ? 'green' : item.status === 'maintenance' ? 'amber' : 'gray'">
                {{ item.status_label }}
              </span>
            </td>
            <td class="small muted">{{ item.remark || '—' }}</td>
            <td style="text-align: right">
              <button class="btn btn-ghost btn-sm" @click="openEdit(item)">编辑</button>
            </td>
          </tr>
        </tbody>
      </table>

      <div v-if="total > size" class="pager">
        <el-pagination layout="total, prev, pager, next" :current-page="page" :page-size="size" :total="total" background @current-change="onPage" />
      </div>
    </div>

    <el-dialog v-model="dialog" :title="editing ? '编辑设施' : '新增设施'" width="560px">
      <div class="form-grid">
        <div class="field full">
          <label>设施名称</label>
          <el-input v-model="form.facility_name" maxlength="100" placeholder="例如：卫生间水龙头" />
        </div>
        <div class="field">
          <label>分类</label>
          <el-select v-model="form.category" style="width: 100%">
            <el-option v-for="item in categories" :key="item" :label="item" :value="item" />
          </el-select>
        </div>
        <div class="field">
          <label>所在楼栋</label>
          <el-select v-model="form.building" filterable style="width: 100%">
            <el-option v-for="item in buildings" :key="item" :label="item" :value="item" />
          </el-select>
        </div>
        <div class="field">
          <label>楼层</label>
          <el-input v-model="form.floor" maxlength="16" />
        </div>
        <div class="field">
          <label>具体位置</label>
          <el-input v-model="form.location" maxlength="100" placeholder="例如：412 卫生间" />
        </div>
        <div class="field">
          <label>状态</label>
          <el-select v-model="form.status" style="width: 100%">
            <el-option label="正常" value="normal" />
            <el-option label="维修中" value="maintenance" />
            <el-option label="停用" value="disabled" />
          </el-select>
        </div>
        <div class="field full">
          <label>备注</label>
          <el-input v-model="form.remark" maxlength="200" />
        </div>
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

const categories = ['供水设施', '照明设施', '门窗设施', '电器设备', '网络设施', '通风设施', '教学设备', '其他设施']
const filters = reactive({ keyword: '', building: '', category: '', status: '' })
const items = ref([])
const buildings = ref([])
const total = ref(0)
const page = ref(1)
const size = 10
const loading = ref(true)
const dialog = ref(false)
const editing = ref(null)
const saving = ref(false)
const form = reactive({
  facility_name: '', category: '供水设施', building: '', floor: '1', location: '', status: 'normal', remark: '',
})

async function load() {
  loading.value = true
  try {
    const data = await http.get('/facilities', {
      params: {
        keyword: filters.keyword || undefined,
        building: filters.building || undefined,
        category: filters.category || undefined,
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
  Object.assign(filters, { keyword: '', building: '', category: '', status: '' })
  search()
}

function onPage(value) {
  page.value = value
  load()
}

function openCreate() {
  editing.value = null
  Object.assign(form, {
    facility_name: '', category: '供水设施', building: buildings.value[0] || '', floor: '1',
    location: '', status: 'normal', remark: '',
  })
  dialog.value = true
}

function openEdit(item) {
  editing.value = item
  Object.assign(form, {
    facility_name: item.facility_name,
    category: item.category,
    building: item.building,
    floor: item.floor,
    location: item.location,
    status: item.status,
    remark: item.remark || '',
  })
  dialog.value = true
}

async function save() {
  if (!form.facility_name || !form.location || !form.building) {
    return ElMessage.warning('请填写设施名称、楼栋与位置')
  }
  saving.value = true
  try {
    if (editing.value) {
      await http.put(`/facilities/${editing.value.id}`, form)
      ElMessage.success('设施已更新')
    } else {
      await http.post('/facilities', form)
      ElMessage.success('设施已新增')
    }
    dialog.value = false
    await load()
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  const options = await http.get('/facilities/options')
  buildings.value = options.buildings
  await load()
})
</script>
