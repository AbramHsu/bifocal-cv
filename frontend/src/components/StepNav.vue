<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{ status: string }>();

const STEPS = [
  { key: "resume", label: "上传简历" },
  { key: "jd", label: "岗位 JD" },
  { key: "context", label: "补充了解" },
  { key: "analyze", label: "分析" },
  { key: "report", label: "报告" },
  { key: "supplement", label: "补充缺口" },
  { key: "final", label: "终稿" },
  { key: "interview", label: "面试准备" },
] as const;

// The backend status says what input exists; the wizard highlights the step the
// user should work on next. Once a resume exists (including `resume_ready`),
// that is the JD step.
const STATUS_STEP: Record<string, string> = {
  created: "resume",
  resume_ready: "jd",
  jd_ready: "jd",
  context_ready: "context",
  analyzed: "report",
  supplemented: "final",
  rewritten: "final",
  checked: "final",
  prepped: "interview",
};

const activeKey = computed(() => STATUS_STEP[props.status] ?? "resume");
const activeIndex = computed(() =>
  STEPS.findIndex((step) => step.key === activeKey.value),
);
const activeLabel = computed(() => STEPS[activeIndex.value]?.label ?? "");
const progress = computed(
  () => `${Math.round(((activeIndex.value + 1) / STEPS.length) * 100)}%`,
);
</script>

<template>
  <nav aria-label="分析进度" class="border-y border-rule py-3">
    <!-- Compact progress on phones; the full trail would need horizontal scroll. -->
    <div class="sm:hidden">
      <div class="flex items-baseline justify-between gap-3 text-[12.5px]">
        <p class="text-ink">
          <span class="tabular-nums text-ink-faint"
            >{{ activeIndex + 1 }} / {{ STEPS.length }}</span
          >
          <span class="mx-2 text-ink-faint" aria-hidden="true">·</span>
          <span class="font-medium">{{ activeLabel }}</span>
        </p>
        <span class="text-[11.5px] text-ink-faint">进行中</span>
      </div>
      <div
        class="mt-2 h-1 w-full bg-rule"
        role="progressbar"
        aria-valuemin="0"
        :aria-valuemax="STEPS.length"
        :aria-valuenow="activeIndex + 1"
        :aria-label="`分析进度：第 ${activeIndex + 1} 步，共 ${STEPS.length} 步`"
      >
        <div
          class="h-full bg-accent transition-[width] duration-300 ease-editorial"
          :style="{ width: progress }"
        ></div>
      </div>
    </div>

    <ol class="hidden items-center gap-x-6 sm:flex sm:flex-wrap">
      <li
        v-for="(step, index) in STEPS"
        :key="step.key"
        :data-step="step.key"
        class="inline-flex shrink-0 items-center gap-2 whitespace-nowrap text-[12.5px] leading-none"
        :class="[
          step.key === activeKey ? 'active text-ink' : '',
          index < activeIndex ? 'completed text-ink-soft' : '',
          index > activeIndex ? 'text-ink-faint' : '',
        ]"
        :aria-current="step.key === activeKey ? 'step' : undefined"
      >
        <span
          class="flex h-6 w-6 items-center justify-center border text-[10.5px] tabular-nums"
          :class="
            step.key === activeKey
              ? 'border-accent bg-accent text-paper'
              : index < activeIndex
                ? 'border-accent bg-accent-soft text-accent'
                : 'border-rule-strong text-ink-faint'
          "
          aria-hidden="true"
        >
          <svg
            v-if="index < activeIndex"
            class="h-3 w-3"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="3"
          >
            <path
              d="m5 13 4 4L19 7"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
          <template v-else>{{ index + 1 }}</template>
        </span>
        <span :class="step.key === activeKey ? 'font-medium' : ''">
          {{ step.label
          }}<span v-if="index < activeIndex" class="sr-only">（已完成）</span>
        </span>
      </li>
    </ol>
  </nav>
</template>
