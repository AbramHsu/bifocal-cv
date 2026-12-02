<script setup lang="ts">
import { nextTick, ref, watch } from "vue";

const props = withDefaults(
  defineProps<{ text: string; busy?: boolean }>(),
  { busy: false },
);
const emit = defineEmits<{ save: [text: string] }>();

const EXAMPLES = [
  "团队在做什么、当前最痛的问题：",
  "团队实际在用的技术栈 / 平台 / 流程：",
  "直属上级的背景、看重什么：",
  "公司阶段、业务重点、近期变化：",
  "工作节奏、协作方式、考核方式：",
  "JD 没写但你知道的隐形要求：",
];

const draft = ref(props.text);
const textarea = ref<HTMLTextAreaElement | null>(null);

watch(
  () => props.text,
  (value) => {
    draft.value = value;
  },
);

function appendExample(example: string): void {
  if (props.busy) return;
  const current = draft.value.trimEnd();
  draft.value = current ? `${current}\n${example}` : example;
  nextTick(() => textarea.value?.focus());
}

function submit(): void {
  if (props.busy) return;
  emit("save", draft.value.trim());
}
</script>

<template>
  <div>
    <p class="max-w-2xl text-pretty text-[13.5px] leading-7 text-ink-soft">
      团队在做什么、看重什么、最近遇到什么问题——这些内容只作为背景，影响怎么组织与突出简历，不会被当作你的履历事实。
    </p>

    <div class="mt-4 flex flex-wrap gap-2">
      <button
        v-for="example in EXAMPLES"
        :key="example"
        type="button"
        class="border border-rule px-2.5 py-1 text-left text-[12px] leading-5 text-ink-soft transition-colors hover:border-accent hover:text-accent disabled:cursor-not-allowed disabled:opacity-50"
        :disabled="busy"
        @click="appendExample(example)"
      >
        {{ example }}
      </button>
    </div>

    <textarea
      ref="textarea"
      v-model="draft"
      rows="8"
      class="mt-4 w-full border border-rule bg-surface px-4 py-3 text-[13.5px] leading-6 text-ink placeholder:text-ink-faint focus:border-accent focus:outline-none"
      :disabled="busy"
      placeholder="例如：团队正在重做结算系统，最痛的是对账慢、月底加班多。直属上级偏工程背景，看重可落地的方案。"
      aria-label="公司 / 团队背景补充"
    ></textarea>

    <div class="mt-5 flex flex-wrap items-center gap-x-5 gap-y-3">
      <button type="button" class="btn-primary" :disabled="busy" @click="submit">
        {{ busy ? "正在分析…" : "开始分析" }}
      </button>
      <span class="text-[12.5px] leading-5 text-ink-faint">
        点击上方提示可以追加模板，再按你的了解补充。
      </span>
    </div>
  </div>
</template>
