<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { RouterLink } from "vue-router";

import { ApiError, messageOf } from "../api/client";
import type { SessionDetail } from "../api/types";
import ErrorNote from "../components/ErrorNote.vue";
import LoadingState from "../components/LoadingState.vue";
import StepNav from "../components/StepNav.vue";
import { useSessionStore } from "../stores/session";

interface UiError {
  code: string;
  text: string;
}

const props = defineProps<{ id: string }>();
const store = useSessionStore();

const loading = ref(true);
const loadError = ref<UiError | null>(null);
const missingOptimized = ref(false);
const generating = ref(false);
const generateError = ref<UiError | null>(null);

const current = computed<SessionDetail | null>(() =>
  store.current && store.current.id === props.id ? store.current : null,
);
const prep = computed(() => current.value?.interview_prep ?? null);
const title = computed(() => {
  const value = current.value?.title ?? "";
  return value.trim() || "面试准备";
});
const finalPath = computed(
  () => `/sessions/${encodeURIComponent(props.id)}/final`,
);
const reportPath = computed(
  () => `/sessions/${encodeURIComponent(props.id)}/report`,
);

function toUiError(error: unknown): UiError {
  if (error instanceof ApiError) {
    return { code: error.code, text: error.message };
  }
  return { code: "", text: messageOf(error) };
}

async function generate(): Promise<void> {
  if (generating.value) return;
  generateError.value = null;
  generating.value = true;
  try {
    await store.interviewPrep(props.id);
  } catch (error) {
    generateError.value = toUiError(error);
  } finally {
    generating.value = false;
  }
}

async function load(): Promise<void> {
  loading.value = true;
  loadError.value = null;
  missingOptimized.value = false;
  try {
    const detail = await store.fetchSession(props.id);
    loading.value = false;
    if (!detail.optimized) {
      missingOptimized.value = true;
      return;
    }
    if (!detail.interview_prep) {
      await generate();
    }
  } catch (error) {
    loadError.value = toUiError(error);
  } finally {
    loading.value = false;
  }
}

onMounted(load);
</script>

<template>
  <section>
    <header class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <p class="eyebrow">面试准备</p>
        <h1 class="page-title mt-2">{{ title }}</h1>
      </div>
      <div class="flex flex-wrap items-center gap-x-5 gap-y-2">
        <RouterLink :to="finalPath" class="btn-quiet">返回终稿</RouterLink>
        <RouterLink :to="reportPath" class="btn-quiet">返回报告</RouterLink>
      </div>
    </header>

    <StepNav v-if="current" :status="current.status" class="mt-8" />

    <LoadingState v-if="loading" label="正在读取面试准备…" :lines="4" />

    <ErrorNote
      v-else-if="loadError"
      class="mt-8"
      :message="loadError.text"
      :code="loadError.code"
      retry-label="重试"
      @retry="load"
    >
      <RouterLink :to="finalPath" class="btn-quiet">返回终稿</RouterLink>
    </ErrorNote>

    <div
      v-else-if="missingOptimized"
      class="mt-10 border-y border-rule px-6 py-12 text-center"
    >
      <p class="text-[12.5px] text-ink-faint">还缺少终稿</p>
      <h2 class="mt-3 font-display text-xl leading-snug text-ink">
        请先生成终稿
      </h2>
      <p class="mx-auto mt-3 max-w-md text-pretty text-[13.5px] leading-7 text-ink-soft">
        面试准备会同时参考匹配报告与改写后的简历；先回到报告提交补充并生成终稿。
      </p>
      <RouterLink :to="reportPath" class="btn-primary mt-7">返回报告与补充</RouterLink>
    </div>

    <template v-else>
      <p v-if="generating" class="notice mt-8" role="status">
        正在基于匹配报告与终稿准备面试方案，模型调用可能需要几十秒，请不要关闭页面。
      </p>

      <ErrorNote
        v-if="generateError"
        class="mt-6"
        :message="generateError.text"
        :code="generateError.code"
        retry-label="重试"
        @retry="generate"
      />

      <template v-if="prep">
        <section class="mt-10">
          <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
            <h2 class="font-display text-xl leading-snug text-ink">优先补强的能力</h2>
            <span class="text-[12.5px] text-ink-faint">按重要性排序，对应报告里的缺口。</span>
          </div>
          <p
            v-if="!prep.priority_gaps.length"
            class="mt-4 border-y border-rule px-5 py-8 text-[13px] text-ink-faint"
          >
            这次没有列出需要优先补强的能力。
          </p>
          <div v-else class="mt-4 space-y-4">
            <article
              v-for="(gap, index) in prep.priority_gaps"
              :key="`gap-${index}`"
              class="border border-rule bg-surface px-5 py-5 sm:px-6"
            >
              <h3 class="text-pretty text-[15px] font-medium leading-7 text-ink">
                {{ gap.area }}
              </h3>
              <p v-if="gap.why" class="mt-2 text-pretty text-[13px] leading-6 text-ink-soft">
                <span class="text-ink-faint">为什么重要：</span>{{ gap.why }}
              </p>
              <p v-if="gap.how" class="mt-1 text-pretty text-[13px] leading-6 text-ink-soft">
                <span class="text-ink-faint">怎么准备：</span>{{ gap.how }}
              </p>
            </article>
          </div>
        </section>

        <section class="mt-12">
          <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
            <h2 class="font-display text-xl leading-snug text-ink">可能的问题</h2>
            <span class="text-[12.5px] text-ink-faint">包含为什么问、怎么答和要准备的证据。</span>
          </div>
          <p
            v-if="!prep.likely_questions.length"
            class="mt-4 border-y border-rule px-5 py-8 text-[13px] text-ink-faint"
          >
            这次没有列出可能的问题。
          </p>
          <ol v-else class="mt-4 divide-y divide-rule border-y border-rule">
            <li
              v-for="(item, index) in prep.likely_questions"
              :key="`question-${index}`"
              class="flex gap-4 px-1 py-6 sm:px-3"
            >
              <span
                class="shrink-0 pt-0.5 font-display text-[12px] tabular-nums text-ink-faint"
                aria-hidden="true"
              >
                {{ String(index + 1).padStart(2, "0") }}
              </span>
              <div class="min-w-0 flex-1">
                <h3 class="text-pretty text-[15px] font-medium leading-7 text-ink">
                  {{ item.question }}
                </h3>
                <p v-if="item.why_asked" class="mt-2 text-pretty text-[13px] leading-6 text-ink-soft">
                  <span class="text-ink-faint">为什么问：</span>{{ item.why_asked }}
                </p>
                <p v-if="item.how_to_answer" class="mt-1 text-pretty text-[13px] leading-6 text-ink-soft">
                  <span class="text-ink-faint">回答思路：</span>{{ item.how_to_answer }}
                </p>
                <div v-if="item.evidence_to_prepare.length" class="mt-2">
                  <p class="text-[12.5px] text-ink-faint">要准备的证据：</p>
                  <ul class="mt-1 list-disc space-y-1 pl-5">
                    <li
                      v-for="(evidence, evidenceIndex) in item.evidence_to_prepare"
                      :key="evidenceIndex"
                      class="text-[13px] leading-6 text-ink-soft"
                    >
                      {{ evidence }}
                    </li>
                  </ul>
                </div>
              </div>
            </li>
          </ol>
        </section>

        <section class="mt-12">
          <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
            <h2 class="font-display text-xl leading-snug text-ink">能力建设计划</h2>
            <span class="text-[12.5px] text-ink-faint">补什么、怎么补、大概周期。</span>
          </div>
          <p
            v-if="!prep.capability_plan.length"
            class="mt-4 border-y border-rule px-5 py-8 text-[13px] text-ink-faint"
          >
            这次没有给出能力建设计划。
          </p>
          <div v-else class="mt-4 space-y-4">
            <article
              v-for="(item, index) in prep.capability_plan"
              :key="`plan-${index}`"
              class="border border-rule bg-surface px-5 py-5 sm:px-6"
            >
              <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
                <h3 class="text-pretty text-[15px] font-medium leading-7 text-ink">
                  {{ item.area }}
                </h3>
                <span
                  v-if="item.timeframe"
                  class="shrink-0 border border-rule-strong px-2 py-0.5 text-[11.5px] leading-5 text-ink-soft"
                >
                  {{ item.timeframe }}
                </span>
              </div>
              <p v-if="item.why" class="mt-2 text-pretty text-[13px] leading-6 text-ink-soft">
                <span class="text-ink-faint">为什么补：</span>{{ item.why }}
              </p>
              <p v-if="item.how_to_build" class="mt-1 text-pretty text-[13px] leading-6 text-ink-soft">
                <span class="text-ink-faint">怎么补：</span>{{ item.how_to_build }}
              </p>
            </article>
          </div>
        </section>
      </template>
    </template>
  </section>
</template>
