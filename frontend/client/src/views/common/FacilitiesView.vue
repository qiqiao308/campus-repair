<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">校园设施</h2>
        <p class="section-sub">查看楼栋与设施台账，报修前可先确认设施位置与状态。</p>
      </div>
      <div class="search-inline">
        <AppIcon name="search" :size="14" />
        <input v-model="keyword" placeholder="搜索设施名称 / 位置" @keyup.enter="reload" />
      </div>
    </div>

    <div class="filter-bar mt-16">
      <el-select v-model="building" placeholder="全部楼栋" clearable style="width: 170px" @change="reload">
        <el-option v-for="item in options.buildings" :key="item" :label="item" :value="item" />
      </el-select>
      <el-select v-model="category" placeholder="全部分类" clearable style="width: 160px" @change="reload">
        <el-option v-for="item in options.categories" :key="item" :label="item" :value="item" />
      </el-select>
      <button class="btn btn-ghost btn-sm" @click="reset">重置</button>
      <span class="small muted">共 {{ total }} 个设施</span>
    </div>

    <div v-if="loading" class="empty">加载中…</div>
    <EmptyState v-else-if="!items.length" icon="building" title="没有找到设施" text="换个关键词或筛选条件试试" />
    <div v-else class="grid grid-3 mt-16">
      <div v-for="item in items" :key="item.id" class="facility card">
        <div class="fac-head">
          <div class="fac-icon"><AppIcon :name="iconOf(item.category)" :size="19" /></div>
          <span class="pill" :class="item.status === 'normal' ? 'green' : item.status === 'maintenance' ? 'amber' : 'gray'">
            {{ item.status_label }}
          </span>
        </div>
        <div class="fac-name">{{ item.facility_name }}</div>
        <div class="fac-loc"><AppIcon name="pin" :size="13" /> {{ item.building }} {{ item.floor }}层 · {{ item.location }}</div>
        <div class="fac-foot">
          <span class="tag">{{ item.category }}</span>
          <button class="btn btn-soft btn-sm" @click="report(item)">去报修</button>
        </div>
      </div>
    </div>

    <div v-if="total > size" class="pager">
      <el-pagination layout="prev, pager, next" :current-page="page" :page-size="size" :total="total" background @current-change="onPage" />
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import http from '../../utils/request'
import AppIcon from '../../components/AppIcon.vue'
import EmptyState from '../../components/EmptyState.vue'

const router = useRouter()
const options = ref({ buildings: [], categories: [] })
const items = ref([])
const total = ref(0)
const page = ref(1)
const size = 9
const keyword = ref('')
const building = ref('')
const category = ref('')
const loading = ref(true)

const ICON_MAP = {
  供水设施: 'droplet',
  照明设施: 'bulb',
  门窗设施: 'door',
  电器设备: 'zap',
  网络设施: 'wifi',
  通风设施: 'snow',
  教学设备: 'image',
}

function iconOf(cat) {
  return ICON_MAP[cat] || 'wrench'
}

async function reload() {
  loading.value = true
  try {
    const data = await http.get('/facilities', {
      params: {
        keyword: keyword.value || undefined,
        building: building.value || undefined,
        category: category.value || undefined,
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

function reset() {
  keyword.value = ''
  building.value = ''
  category.value = ''
  page.value = 1
  reload()
}

function onPage(value) {
  page.value = value
  reload()
}

function report(item) {
  router.push({ path: '/repair/create', query: { building: item.building, floor: item.floor, room: item.location.split(' ')[0] } })
}

onMounted(async () => {
  options.value = await http.get('/facilities/options')
  await reload()
})
</script>

<style scoped>
.search-inline { display: flex; align-items: center; gap: 6px; background: #fff; border: 1px solid var(--line); border-radius: 999px; padding: 0 12px; height: 38px; }
.search-inline input { border: 0; outline: 0; background: transparent; font-size: 12.5px; width: 200px; }
.facility { padding: 16px; transition: transform 0.16s, box-shadow 0.16s; }
.facility:hover { transform: translateY(-2px); box-shadow: var(--shadow); }
.fac-head { display: flex; justify-content: space-between; align-items: flex-start; }
.fac-icon { width: 38px; height: 38px; border-radius: 11px; background: var(--brand-50); color: var(--brand-700); display: grid; place-items: center; }
.fac-name { font-size: 15px; font-weight: 700; margin-top: 12px; }
.fac-loc { display: flex; align-items: center; gap: 4px; font-size: 12px; color: var(--muted); margin-top: 6px; }
.fac-foot { display: flex; justify-content: space-between; align-items: center; margin-top: 14px; }
</style>
