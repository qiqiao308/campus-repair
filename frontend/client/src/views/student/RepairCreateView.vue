<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">提交报修</h2>
        <p class="section-sub">描述越具体，维修人员准备越充分。不确定怎么填？可以让小维帮你整理。</p>
      </div>
      <button class="btn btn-ghost" @click="$router.push('/agent')">
        <AppIcon name="sparkles" :size="16" /> 让小维帮我填
      </button>
    </div>

    <div v-if="created" class="card success-card mt-20">
      <div class="success-icon"><AppIcon name="check" :size="28" /></div>
      <h3>报修提交成功</h3>
      <p>工单编号 <b class="mono">{{ created.order_no }}</b>，管理员审核后会尽快安排维修人员。</p>
      <div class="row gap-10 mt-20">
        <button class="btn btn-primary" @click="$router.push(`/orders/${created.id}`)">查看工单</button>
        <button class="btn btn-ghost" @click="reset">继续报修</button>
        <button class="btn btn-ghost" @click="$router.push('/orders')">我的工单</button>
      </div>
    </div>

    <div v-else class="create-grid mt-20">
      <div class="card">
        <div class="card-title">故障信息</div>
        <div class="form-grid mt-16">
          <div class="field">
            <label>报修楼栋 <i>*</i></label>
            <el-select v-model="form.building" filterable placeholder="选择楼栋" style="width: 100%" @change="onBuildingChange">
              <el-option v-for="item in options.buildings" :key="item" :label="item" :value="item" />
            </el-select>
          </div>
          <div class="field">
            <label>楼层 / 房间 <i>*</i></label>
            <div class="row gap-8">
              <el-input v-model="form.floor" placeholder="楼层" style="width: 42%" />
              <el-input v-model="form.room" placeholder="房间号" />
            </div>
          </div>
          <div class="field full">
            <label>设施（选填）</label>
            <el-select v-model="form.facility_id" filterable clearable placeholder="选择具体设施，可留空" style="width: 100%" @change="onFacilityChange">
              <el-option
                v-for="item in facilityOptions"
                :key="item.id"
                :label="`${item.facility_name} · ${item.location}`"
                :value="item.id"
              />
            </el-select>
            <div class="hint">选择设施后会自动带出楼层与位置，便于维修人员定位。</div>
          </div>
          <div class="field">
            <label>故障分类 <i>*</i></label>
            <el-select v-model="form.fault_category" placeholder="选择分类" style="width: 100%">
              <el-option v-for="item in categories" :key="item" :label="item" :value="item" />
            </el-select>
          </div>
          <div class="field">
            <label>紧急程度</label>
            <div class="segment">
              <button
                v-for="item in urgencies"
                :key="item.value"
                type="button"
                :class="{ active: form.urgency === item.value }"
                @click="form.urgency = item.value"
              >
                {{ item.label }}
              </button>
            </div>
          </div>
          <div class="field full">
            <label>故障描述 <i>*</i></label>
            <el-input
              v-model="form.fault_description"
              type="textarea"
              :rows="4"
              maxlength="1000"
              show-word-limit
              placeholder="例如：宿舍卫生间水龙头一直漏水，关不紧，地面已经积水，希望尽快处理。"
            />
          </div>
          <div class="field full">
            <label>现场照片（选填，最多 6 张）</label>
            <ImageUploader v-model="form.images" :limit="6" />
          </div>
          <div class="field">
            <label>期望上门时间（选填）</label>
            <el-date-picker
              v-model="form.appointment_time"
              type="datetime"
              placeholder="选择时间"
              value-format="YYYY-MM-DDTHH:mm:ss"
              style="width: 100%"
            />
          </div>
        </div>

        <div v-if="error" class="notice red mt-16">{{ error }}</div>

        <div class="row gap-10 mt-20">
          <button class="btn btn-primary" :disabled="submitting" @click="submit">
            {{ submitting ? '提交中…' : '提交报修' }}
          </button>
          <button class="btn btn-ghost" @click="reset">重置</button>
        </div>
      </div>

      <div class="side">
        <div class="card">
          <div class="card-title">填写建议</div>
          <ul class="tips mt-12">
            <li><span>1</span>写清楼栋、楼层与房间号，维修人员才能一次找到位置。</li>
            <li><span>2</span>描述现象而不是猜测原因，例如「关不紧持续滴水」。</li>
            <li><span>3</span>上传现场照片，可显著减少电话确认次数。</li>
            <li><span>4</span>漏水、漏电等危险情况请选择「紧急」，并先做断电、关阀处理。</li>
          </ul>
        </div>

        <div class="card mt-16">
          <div class="card-title">报修流程</div>
          <div class="flow mt-16">
            <div v-for="(step, index) in flow" :key="step" class="flow-item">
              <div class="dot">{{ index + 1 }}</div>
              <div>
                <b>{{ step }}</b>
                <small>{{ flowDesc[index] }}</small>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../../utils/request'
import AppIcon from '../../components/AppIcon.vue'
import ImageUploader from '../../components/ImageUploader.vue'

defineOptions({ name: 'RepairCreateView' })

const route = useRoute()

const options = ref({ buildings: [], categories: [] })
const facilities = ref([])
const submitting = ref(false)
const created = ref(null)
const error = ref('')

const categories = ['照明故障', '供水故障', '门窗故障', '电器故障', '网络故障', '空调故障', '课桌椅故障', '其他设施故障']
const urgencies = [
  { value: 'low', label: '一般' },
  { value: 'normal', label: '较急' },
  { value: 'urgent', label: '紧急' },
]
const flow = ['提交报修', '管理员审核', '维修人员上门', '验收评价']
const flowDesc = ['填写故障与位置', '核实信息并派单', '接单后联系你', '确认结果并打分']

const form = reactive({
  building: '',
  floor: '',
  room: '',
  facility_id: null,
  fault_category: '',
  urgency: 'normal',
  fault_description: '',
  images: [],
  appointment_time: null,
})

const facilityOptions = computed(() => facilities.value)

async function loadFacilities() {
  if (!form.building) {
    facilities.value = []
    return
  }
  const data = await http.get('/facilities', { params: { building: form.building, size: 100, status: 'normal' } })
  facilities.value = data.items
}

function onBuildingChange() {
  form.facility_id = null
  loadFacilities()
}

function onFacilityChange(id) {
  const facility = facilities.value.find((item) => item.id === id)
  if (facility) {
    form.floor = facility.floor
    form.room = facility.location.split(' ')[0] || facility.location
  }
}

function reset() {
  created.value = null
  error.value = ''
  Object.assign(form, {
    building: '',
    floor: '',
    room: '',
    facility_id: null,
    fault_category: '',
    urgency: 'normal',
    fault_description: '',
    images: [],
    appointment_time: null,
  })
}

async function submit() {
  error.value = ''
  if (!form.building || !form.room) {
    error.value = '请填写楼栋与房间号'
    return
  }
  if (!form.fault_category) {
    error.value = '请选择故障分类'
    return
  }
  if (form.fault_description.trim().length < 5) {
    error.value = '请把故障现象描述清楚（至少 5 个字）'
    return
  }
  submitting.value = true
  try {
    const order = await http.post('/repair-orders', {
      building: form.building,
      floor: form.floor || '1',
      room: form.room,
      facility_id: form.facility_id || null,
      fault_category: form.fault_category,
      urgency: form.urgency,
      fault_description: form.fault_description.trim(),
      images: form.images,
      appointment_time: form.appointment_time,
    })
    created.value = order
    ElMessage.success('报修已提交')
  } catch (err) {
    error.value = err.message || '提交失败'
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  options.value = await http.get('/facilities/options')
  if (route.query.building) {
    form.building = String(route.query.building)
    if (route.query.floor) form.floor = String(route.query.floor)
    if (route.query.room) form.room = String(route.query.room)
    await loadFacilities()
  }
})
</script>

<style scoped>
.create-grid { display: grid; grid-template-columns: minmax(0, 1fr) 320px; gap: 16px; }
.field i { color: var(--red); font-style: normal; }
.segment { display: inline-flex; background: #f4f1e9; border-radius: 11px; padding: 4px; gap: 4px; }
.segment button {
  border: 0; background: transparent; padding: 7px 16px; border-radius: 8px;
  font-size: 13px; color: var(--muted); cursor: pointer;
}
.segment button.active { background: #fff; color: var(--brand-700); font-weight: 600; box-shadow: var(--shadow-sm); }
.tips li { display: flex; gap: 9px; font-size: 12.5px; color: var(--ink-2); line-height: 1.65; margin-bottom: 10px; }
.tips li span { width: 18px; height: 18px; flex: 0 0 auto; border-radius: 50%; background: var(--brand-50); color: var(--brand-700); font-size: 11px; display: grid; place-items: center; margin-top: 1px; }
.flow-item { display: flex; gap: 10px; padding-bottom: 14px; position: relative; }
.flow-item::before { content: ""; position: absolute; left: 11px; top: 24px; bottom: 0; width: 1px; background: var(--line); }
.flow-item:last-child::before { display: none; }
.flow-item .dot { width: 22px; height: 22px; border-radius: 50%; background: var(--brand-50); color: var(--brand-700); font-size: 11px; display: grid; place-items: center; flex: 0 0 auto; z-index: 1; }
.flow-item b { font-size: 12.5px; display: block; }
.flow-item small { font-size: 11.5px; color: var(--muted); }
.success-card { text-align: center; padding: 46px 24px; }
.success-icon { width: 62px; height: 62px; border-radius: 50%; background: var(--brand-50); color: var(--brand); display: grid; place-items: center; margin: 0 auto 16px; }
.success-card h3 { font-size: 20px; }
.success-card p { color: var(--muted); font-size: 13px; margin-top: 8px; }
.success-card .row { justify-content: center; }
@media (max-width: 1080px) { .create-grid { grid-template-columns: 1fr; } }
</style>
