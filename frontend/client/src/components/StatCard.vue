<template>
  <div class="stat-card" :class="`tone-${tone}`">
    <div class="icon" :class="`tone-${tone}`">
      <AppIcon :name="icon" :size="21" />
    </div>
    <div class="meta">
      <div class="label">{{ label }}</div>
      <div class="value">
        {{ value }}<small v-if="suffix">{{ suffix }}</small>
      </div>
      <div v-if="trend !== null && trend !== undefined" class="trend" :class="{ down: trend < 0 }">
        <AppIcon name="chart" :size="12" />
        <span>较上月 {{ trend >= 0 ? '+' : '' }}{{ trend }}%</span>
      </div>
      <div v-else-if="hint" class="trend hint">{{ hint }}</div>
    </div>
    <slot />
  </div>
</template>

<script setup>
import AppIcon from './AppIcon.vue'

defineProps({
  label: { type: String, default: '' },
  value: { type: [String, Number], default: 0 },
  suffix: { type: String, default: '' },
  icon: { type: String, default: 'clipboard' },
  tone: { type: String, default: 'green' },
  trend: { type: [Number, null], default: null },
  hint: { type: String, default: '' },
})
</script>

<style scoped>
.stat-card {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  padding: 18px 18px 16px;
  display: flex;
  gap: 14px;
  align-items: flex-start;
  box-shadow: var(--shadow-sm);
  transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.stat-card:hover { transform: translateY(-2px); box-shadow: var(--shadow); }
.icon {
  width: 44px; height: 44px; border-radius: 13px;
  display: grid; place-items: center; flex: 0 0 auto;
}
.icon.tone-green { background: #e6f2ec; color: #1f7a5a; }
.icon.tone-amber { background: #fbf0df; color: #c07a25; }
.icon.tone-blue { background: #e9f0fa; color: #3f72b8; }
.icon.tone-red { background: #fbeae8; color: #c1544c; }
.meta { min-width: 0; }
.label { font-size: 13px; color: var(--muted); }
.value { font-size: 30px; font-weight: 700; line-height: 1.25; letter-spacing: -0.8px; margin-top: 2px; }
.value small { font-size: 13px; font-weight: 500; color: var(--muted); margin-left: 4px; letter-spacing: 0; }
.trend { display: flex; align-items: center; gap: 4px; font-size: 11.5px; color: var(--brand); margin-top: 2px; }
.trend.down { color: var(--red); }
.trend.hint { color: var(--muted); }
</style>
