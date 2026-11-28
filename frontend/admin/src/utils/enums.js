export const STATUS_META = {
  pending_review: { label: '待审核', tone: 'amber', progress: 10 },
  rejected: { label: '审核驳回', tone: 'red', progress: 0 },
  pending_dispatch: { label: '待派单', tone: 'amber', progress: 30 },
  pending_accept: { label: '待接单', tone: 'blue', progress: 45 },
  processing: { label: '维修中', tone: 'green', progress: 65 },
  pending_confirm: { label: '待验收', tone: 'blue', progress: 90 },
  completed: { label: '已完成', tone: 'green', progress: 100 },
  cancelled: { label: '已取消', tone: 'gray', progress: 0 },
}

export const URGENCY_META = {
  low: { label: '一般', tone: 'gray' },
  normal: { label: '较急', tone: 'amber' },
  urgent: { label: '紧急', tone: 'red' },
}

export const CATEGORY_ICONS = {
  照明故障: 'bulb',
  供水故障: 'droplet',
  门窗故障: 'door',
  电器故障: 'zap',
  网络故障: 'wifi',
  空调故障: 'snow',
  课桌椅故障: 'chair',
  其他设施故障: 'wrench',
}

export const OPERATION_STATUS_META = {
  pending: { label: '待客户授权', tone: 'amber' },
  authorized: { label: '已授权待执行', tone: 'green' },
  rejected: { label: '客户已拒绝', tone: 'gray' },
  revoked: { label: '客户已撤销', tone: 'red' },
  executed: { label: '已执行', tone: 'green' },
  expired: { label: '授权已过期', tone: 'gray' },
  failed: { label: '执行失败', tone: 'red' },
}

export const ROLE_LABELS = {
  student: '学生',
  repairer: '维修人员',
  support: '客服人员',
  admin: '管理员',
}

export function statusMeta(status) {
  return STATUS_META[status] || { label: status || '未知', tone: 'gray', progress: 0 }
}

export function urgencyMeta(urgency) {
  return URGENCY_META[urgency] || { label: urgency || '一般', tone: 'gray' }
}
