<script setup lang="ts">
import { computed } from "vue";

import type { Blocker, Lens } from "../api/types";

const props = defineProps<{
  title: string;
  lens: Lens & { blockers?: Blocker[] };
  tone: "screen" | "compete";
}>();

const DISCLAIMER = "这是基于你提供材料的相对判断，不是录用概率承诺";

const VERDICT_LABELS: Record<string, string> = {
  high: "高",
  medium: "中等",
  low: "低",
};

const SUBSCORE_LABELS: Record<string, string> = {
  hard_constraints: "硬条件",
  must_have_coverage: "必备要求覆盖",
  seniority_fit: "职级匹配",
  domain_fit: "行业匹配",
  education_cert: "学历与证书",
  ats_readability: "可解析性",
  depth_of_evidence: "证据深度",
  impact_metrics: "成果与数字",
  scope_ownership: "范围与主导",
  relevance_recency: "相关与时效",
  differentiation: "差异点",
};

const verdictLabel = computed(
  () => VERDICT_LABELS[props.lens.verdict] ?? "未知",
);

const toneLabel = computed(() =>
  props.tone === "screen" ? "招聘官 / ATS 视角" : "用人经理视角",
);

const blockers = computed(() => props.lens.blockers ?? []);

const subscoreLabel = (id: string): string => SUBSCORE_LABELS[id] ?? id;

function pct(value: number): string {
  const clamped = Number.isFinite(value) ? Math.min(100, Math.max(0, value)) : 0;
  return `${clamped}%`;
}
</script>

<template>
  <section class="flex h-full flex-col border border-rule bg-surface px-5 py-6 sm:px-6">
    <div class="flex items-center gap-2">
      <span
        class="h-1.5 w-1.5 rounded-full"
        :class="tone === 'screen' ? 'bg-accent' : 'bg-ink'"
        aria-hidden="true"
      ></span>
      <p class="text-[11.5px] tracking-[0.18em] text-ink-faint">
        {{ toneLabel }}
      </p>
    </div>
    <h3 class="mt-2 font-display text-[17px] leading-snug text-ink">
      {{ title }}
    </h3>

    <div class="mt-5 flex items-baseline gap-3">
      <span
        class="font-display text-[3.4rem] leading-none tabular-nums"
        :class="tone === 'screen' ? 'text-accent' : 'text-ink'"
      >
        {{ lens.score }}
      </span>
      <span class="text-[12.5px] text-ink-faint">/ 100</span>
      <span
        class="ml-auto border px-2 py-0.5 text-[12px] leading-5"
        :class="
          tone === 'screen'
            ? 'border-accent text-accent'
            : 'border-rule-strong text-ink-soft'
        "
      >
        判断：{{ verdictLabel }}
      </span>
    </div>

    <div
      class="mt-4 h-1 w-full bg-rule"
      role="meter"
      aria-valuemin="0"
      aria-valuemax="100"
      :aria-valuenow="lens.score"
      :aria-label="`${title}得分 ${lens.score} / 100`"
    >
      <div
        class="h-full transition-[width] duration-500 ease-editorial"
        :class="tone === 'screen' ? 'bg-accent' : 'bg-ink'"
        :style="{ width: pct(lens.score) }"
      ></div>
    </div>

    <div
      v-if="blockers.length"
      class="mt-5 border-l-2 border-danger bg-danger-soft px-4 py-3"
    >
      <p class="flex items-center gap-1.5 text-[11.5px] tracking-[0.18em] text-danger">
        <svg
          class="h-3.5 w-3.5 shrink-0"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          aria-hidden="true"
        >
          <path
            d="M12 9v4m0 4h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
        阻断项
      </p>
      <ul class="mt-2 space-y-1.5">
        <li
          v-for="(blocker, index) in blockers"
          :key="blocker.requirement_id || index"
          class="text-pretty text-[12.5px] leading-6 text-ink-soft"
        >
          {{ blocker.text }}
        </li>
      </ul>
    </div>

    <details v-if="lens.subscores.length" class="group mt-6 border-t border-rule pt-4">
      <summary
        class="flex cursor-pointer list-none select-none items-center justify-between gap-3 text-[12.5px] text-ink-soft transition-colors hover:text-ink [&::-webkit-details-marker]:hidden"
      >
        <span>评分明细（{{ lens.subscores.length }} 项）</span>
        <span
          class="text-[15px] leading-none text-ink-faint transition-transform duration-150 group-open:rotate-45"
          aria-hidden="true"
        >
          +
        </span>
      </summary>
      <ul class="mt-4 space-y-4">
        <li
          v-for="subscore in lens.subscores"
          :key="subscore.id"
          class="text-[12.5px] leading-6"
        >
          <div class="flex items-baseline justify-between gap-3">
            <span class="font-medium text-ink">{{ subscoreLabel(subscore.id) }}</span>
            <span class="tabular-nums text-ink-soft">{{ subscore.score }}</span>
          </div>
          <div class="mt-1 h-px w-full bg-rule" aria-hidden="true">
            <div
              class="h-px bg-ink-soft"
              :style="{ width: pct(subscore.score) }"
            ></div>
          </div>
          <p v-if="subscore.rationale" class="mt-1.5 text-pretty text-ink-soft">
            {{ subscore.rationale }}
          </p>
          <ul v-if="subscore.evidence.length" class="mt-2 space-y-1">
            <li
              v-for="(item, index) in subscore.evidence"
              :key="index"
              class="border-l border-rule pl-3 text-ink-faint"
            >
              {{ item }}
            </li>
          </ul>
        </li>
      </ul>
    </details>

    <p class="mt-auto pt-6 text-[11.5px] leading-5 text-ink-faint">
      {{ DISCLAIMER }}
    </p>
  </section>
</template>
