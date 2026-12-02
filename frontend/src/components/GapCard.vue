<script setup lang="ts">
import { computed } from "vue";

import type { Gap, NewExperience } from "../api/types";
import {
  isPendingTarget,
  type GapDraft,
  type SupplementRefOption,
} from "../lib/supplements";

const props = withDefaults(
  defineProps<{
    gap: Gap;
    modelValue: GapDraft;
    existing?: { quote: string; section: string } | null;
    refOptions?: SupplementRefOption[];
    disabled?: boolean;
  }>(),
  { existing: null, refOptions: () => [], disabled: false },
);

const emit = defineEmits<{ "update:modelValue": [value: GapDraft] }>();

const SEVERITY_LABELS: Record<string, string> = {
  blocking: "硬缺口",
  important: "重要缺口",
  nice: "加分项",
};

const severityLabel = computed(
  () => SEVERITY_LABELS[props.gap.severity] ?? props.gap.severity,
);

const answer = computed({
  get: () => props.modelValue.answer,
  set: (value: string) => patch({ answer: value }),
});

const targetType = computed({
  get: () => props.modelValue.targetType,
  // A ref is only meaningful inside one placement type; reset it so a stale
  // experience ref can never be submitted with a project target.
  set: (value: GapDraft["targetType"]) => patch({ targetType: value, ref: null }),
});

const confirmedTrue = computed({
  get: () => props.modelValue.confirmedTrue,
  set: (value: boolean) => patch({ confirmedTrue: value }),
});

const refValue = computed({
  get: () => props.modelValue.ref ?? "",
  set: (value: string) => patch({ ref: value || null }),
});

const filteredRefOptions = computed(() =>
  props.refOptions.filter((option) =>
    props.modelValue.targetType === "project"
      ? option.kind === "project"
      : option.kind === "experience",
  ),
);

const pending = computed(() => isPendingTarget(props.modelValue));

function experienceField(field: "company" | "title" | "start" | "end") {
  return computed({
    get: () => props.modelValue.newExperience[field],
    set: (value: string) => patchExperience({ [field]: value }),
  });
}

const company = experienceField("company");
const experienceTitle = experienceField("title");
const experienceStart = experienceField("start");
const experienceEnd = experienceField("end");

const bulletsText = computed({
  get: () => props.modelValue.newExperience.bullets.join("\n"),
  // Keep blank lines while editing so Enter can start a new bullet; empty
  // lines are filtered out when the supplement is built for submit.
  set: (value: string) =>
    patchExperience({ bullets: value.split("\n") }),
});

const incompleteNewExperience = computed(() => {
  if (props.modelValue.targetType !== "new_experience") return false;
  const item = props.modelValue.newExperience;
  return (
    !item.company.trim() ||
    !item.title.trim() ||
    !item.start.trim() ||
    !item.end.trim() ||
    !props.modelValue.confirmedTrue
  );
});

function patch(partial: Partial<GapDraft>): void {
  emit("update:modelValue", { ...props.modelValue, ...partial });
}

function patchExperience(partial: Partial<NewExperience>): void {
  patch({
    newExperience: { ...props.modelValue.newExperience, ...partial },
  });
}
</script>

<template>
  <article
    class="border border-rule bg-surface px-5 py-6 sm:px-6"
    :class="gap.severity === 'blocking' ? 'border-l-2 border-l-danger' : ''"
  >
    <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-2">
      <h4 class="max-w-2xl text-pretty text-[15px] font-medium leading-7 text-ink">
        {{ gap.requirement }}
      </h4>
      <span
        class="shrink-0 border px-2 py-0.5 text-[11.5px] leading-5"
        :class="
          gap.severity === 'blocking'
            ? 'border-danger text-danger'
            : 'border-rule-strong text-ink-soft'
        "
      >
        {{ severityLabel }}
      </span>
    </div>

    <p v-if="gap.why_it_matters" class="mt-3 text-pretty text-[13px] leading-6 text-ink-soft">
      {{ gap.why_it_matters }}
    </p>

    <div v-if="existing" class="mt-4 border-l-2 border-rule-strong pl-4">
      <p class="text-[11.5px] tracking-[0.12em] text-ink-faint">简历里已有的相关内容</p>
      <blockquote class="mt-1 font-display text-[13.5px] leading-6 text-ink-soft">
        {{ existing.quote }}
      </blockquote>
      <p v-if="existing.section" class="mt-1 text-[11.5px] text-ink-faint">
        简历 · {{ existing.section }}
      </p>
    </div>

    <p v-if="gap.interview_risk" class="mt-4 text-[12.5px] leading-6 text-ink-soft">
      <span class="text-ink-faint">面试官可能追问：</span>{{ gap.interview_risk }}
    </p>

    <p v-if="gap.suggested_supplement_hint" class="mt-2 text-[12.5px] leading-6 text-ink-soft">
      <span class="text-ink-faint">建议补充：</span>{{ gap.suggested_supplement_hint }}
    </p>

    <label :for="`gap-answer-${gap.id}`" class="label mt-5 block">
      {{ gap.ask_user || "这条缺口你能补充什么？" }}
    </label>
    <textarea
      :id="`gap-answer-${gap.id}`"
      v-model="answer"
      rows="3"
      class="mt-2 w-full border border-rule bg-paper px-3.5 py-2.5 text-[13.5px] leading-6 text-ink placeholder:text-ink-faint focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
      :disabled="disabled"
      placeholder="只写真实发生过的内容：项目 / 数字 / 工具 / 场景。没有就留空。"
    ></textarea>

    <div class="mt-4 flex flex-wrap items-center gap-x-3 gap-y-2">
      <label :for="`gap-target-${gap.id}`" class="text-[12.5px] text-ink-soft">
        放到哪里
      </label>
      <select
        :id="`gap-target-${gap.id}`"
        v-model="targetType"
        class="border border-rule bg-paper px-2.5 py-1.5 text-[12.5px] text-ink focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
        :disabled="disabled"
      >
        <option value="existing">现有经历</option>
        <option value="project">项目</option>
        <option value="skill">技能</option>
        <option value="new_experience">一段漏掉的经历</option>
      </select>
    </div>

    <div
      v-if="modelValue.targetType === 'existing' || modelValue.targetType === 'project'"
      class="mt-3"
    >
      <label :for="`gap-ref-${gap.id}`" class="text-[12.5px] text-ink-soft">
        指向哪一条{{ modelValue.targetType === "project" ? "项目" : "经历" }}
      </label>
      <select
        :id="`gap-ref-${gap.id}`"
        v-model="refValue"
        class="mt-1 block w-full border border-rule bg-paper px-2.5 py-1.5 text-[13px] text-ink focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
        :disabled="disabled"
      >
        <option value="">不指定（待确认，不进入改写）</option>
        <option v-for="option in filteredRefOptions" :key="option.value" :value="option.value">
          {{ option.label }}
        </option>
      </select>
      <p v-if="!filteredRefOptions.length" class="hint">
        简历里没有可定位的{{ modelValue.targetType === "project" ? "项目" : "经历" }}，这条补充会先标为待确认。
      </p>
      <p
        v-if="pending"
        class="mt-2 border-l-2 border-danger bg-danger-soft px-3 py-2 text-[12px] leading-5 text-danger"
      >
        待确认（未定位，不进入改写）：请选择具体{{ modelValue.targetType === "project" ? "项目" : "经历" }}，或留空后仍可提交，由你之后补充定位。
      </p>
    </div>

    <div
      v-if="modelValue.targetType === 'new_experience'"
      class="mt-4 border-t border-rule pt-4"
    >
      <div class="grid gap-3 sm:grid-cols-2">
        <label class="block text-[12.5px] text-ink-soft">
          公司
          <input
            v-model="company"
            type="text"
            class="mt-1 block w-full border border-rule bg-paper px-2.5 py-1.5 text-[13px] text-ink focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
            :disabled="disabled"
            placeholder="公司或组织名称"
          />
        </label>
        <label class="block text-[12.5px] text-ink-soft">
          职位
          <input
            v-model="experienceTitle"
            type="text"
            class="mt-1 block w-full border border-rule bg-paper px-2.5 py-1.5 text-[13px] text-ink focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
            :disabled="disabled"
            placeholder="担任的角色"
          />
        </label>
        <label class="block text-[12.5px] text-ink-soft">
          开始时间
          <input
            v-model="experienceStart"
            type="text"
            class="mt-1 block w-full border border-rule bg-paper px-2.5 py-1.5 text-[13px] text-ink focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
            :disabled="disabled"
            placeholder="例如 2023.06"
          />
        </label>
        <label class="block text-[12.5px] text-ink-soft">
          结束时间
          <input
            v-model="experienceEnd"
            type="text"
            class="mt-1 block w-full border border-rule bg-paper px-2.5 py-1.5 text-[13px] text-ink focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
            :disabled="disabled"
            placeholder="例如 至今"
          />
        </label>
      </div>

      <label class="mt-3 block text-[12.5px] text-ink-soft">
        做了什么（每行一条）
        <textarea
          v-model="bulletsText"
          rows="3"
          class="mt-1 block w-full border border-rule bg-paper px-2.5 py-1.5 text-[13px] leading-6 text-ink focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
          :disabled="disabled"
          placeholder="例如：把对账流程自动化，每月节省 20 小时。"
        ></textarea>
      </label>

      <label class="mt-3 flex items-start gap-2 text-[12.5px] leading-6 text-ink-soft">
        <input
          v-model="confirmedTrue"
          type="checkbox"
          class="mt-1.5 accent-accent disabled:cursor-not-allowed"
          :disabled="disabled"
        />
        <span>我确认这段经历是真实的，可以写进简历。</span>
      </label>

      <p
        v-if="incompleteNewExperience && modelValue.answer.trim()"
        class="mt-2 text-[12px] leading-5 text-danger"
      >
        新增经历需要填写公司、职位、开始与结束时间，并勾选确认，否则无法提交。
      </p>
    </div>
  </article>
</template>
