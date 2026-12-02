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
</script>

<template>
  <nav aria-label="分析进度" class="border-y border-rule py-4">
    <ol class="flex flex-wrap items-center gap-x-5 gap-y-2 sm:gap-x-6">
      <li
        v-for="(step, index) in STEPS"
        :key="step.key"
        :data-step="step.key"
        class="inline-flex items-center gap-2 text-[12.5px] leading-none"
        :class="[
          step.key === activeKey ? 'active text-ink' : '',
          index < activeIndex ? 'completed text-ink-soft' : '',
          index > activeIndex ? 'text-ink-faint' : '',
        ]"
        :aria-current="step.key === activeKey ? 'step' : undefined"
      >
        <span
          class="flex h-5 w-5 items-center justify-center border text-[10.5px] tabular-nums"
          :class="
            step.key === activeKey
              ? 'border-accent bg-accent text-paper'
              : index < activeIndex
                ? 'border-accent text-accent'
                : 'border-rule text-ink-faint'
          "
          aria-hidden="true"
        >
          {{ index + 1 }}
        </span>
        <span :class="step.key === activeKey ? 'font-medium' : ''">{{ step.label }}</span>
      </li>
    </ol>
  </nav>
</template>
