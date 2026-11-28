<template>
  <div class="timeline">
    <div v-for="(log, index) in logs" :key="log.id" class="node" :class="{ last: index === logs.length - 1 }">
      <div class="dot"></div>
      <div class="body">
        <div class="line1">
          <span class="action">{{ log.action_label || log.action }}</span>
          <span class="operator">{{ log.operator_name }}</span>
        </div>
        <div v-if="log.remark" class="remark">{{ log.remark }}</div>
        <div class="time">{{ formatDate(log.created_at) }}</div>
      </div>
    </div>
    <div v-if="!logs.length" class="empty-tip">暂无流转记录</div>
  </div>
</template>

<script setup>
import { formatDate } from '../utils/format'

defineProps({
  logs: { type: Array, default: () => [] },
})
</script>

<style scoped>
.timeline { position: relative; padding-left: 4px; }
.node { position: relative; padding: 0 0 20px 22px; }
.node::before {
  content: ""; position: absolute; left: 4px; top: 12px; bottom: 0; width: 1px; background: #e6e1d4;
}
.node.last::before { display: none; }
.dot {
  position: absolute; left: 0; top: 5px; width: 9px; height: 9px; border-radius: 50%;
  background: #fff; border: 2px solid var(--brand-500);
}
.node:first-child .dot { background: var(--brand-500); }
.line1 { display: flex; align-items: center; gap: 8px; }
.action { font-size: 13px; font-weight: 600; }
.operator { font-size: 11.5px; color: var(--muted); background: #f4f1e9; padding: 2px 7px; border-radius: 6px; }
.remark { font-size: 12.5px; color: var(--ink-2); margin-top: 4px; line-height: 1.55; }
.time { font-size: 11px; color: var(--muted-2); margin-top: 4px; }
.empty-tip { color: var(--muted); font-size: 12.5px; padding: 8px 0 4px; }
</style>
