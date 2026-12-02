<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { RouterLink, useRouter } from "vue-router";

import { ApiError, messageOf } from "../api/client";
import type {
  Gap,
  MatchReport,
  SessionDetail,
  SupplementIn,
  SupplementTarget,
} from "../api/types";
import GapCard, { emptyDraft, type GapDraft } from "../components/GapCard.vue";
import MatchList from "../components/MatchList.vue";
import ScoreCard from "../components/ScoreCard.vue";
import StepNav from "../components/StepNav.vue";
import { useSessionStore } from "../stores/session";

interface UiError {
  code: string;
  text: string;
}

const props = defineProps<{ id: string }>();
const store = useSessionStore();
const router = useRouter();

const SEVERITY_RANK: Record<string, number> = {
  blocking: 0,
  important: 1,
  nice: 2,
};

const report = ref<MatchReport | null>(null);
const loading = ref(true);
const loadError = ref<UiError | null>(null);
const stale = ref(false);

const drafts = ref<Record<string, GapDraft>>({});
const globalAnswer = ref("");
const submitting = ref(false);
const submitError = ref<UiError | null>(null);
const phase = ref<"idle" | "supplements" | "rewrite">("idle");

const current = computed<SessionDetail | null>(() =>
  store.current && store.current.id === props.id ? store.current : null,
);
const title = computed(() => {
  const value = current.value?.title ?? "";
  return value.trim() || "分析报告";
});
const sessionPath = computed(
  () => `/sessions/${encodeURIComponent(props.id)}`,
);
const finalPath = computed(
  () => `/sessions/${encodeURIComponent(props.id)}/final`,
);

const sortedGaps = computed<Gap[]>(() =>
  [...(report.value?.gaps ?? [])].sort(
    (a, b) =>
      (SEVERITY_RANK[a.severity] ?? SEVERITY_RANK.important) -
      (SEVERITY_RANK[b.severity] ?? SEVERITY_RANK.important),
  ),
);

const existingByRequirement = computed(() => {
  const map = new Map<string, { quote: string; section: string }>();
  for (const match of report.value?.matches ?? []) {
    const key = match.requirement.trim();
    if (!key || !match.resume_quote.trim() || map.has(key)) continue;
    map.set(key, {
      quote: match.resume_quote,
      section: match.resume_section,
    });
  }
  return map;
});

const activeDrafts = computed(() =>
  sortedGaps.value
    .map((gap) => drafts.value[gap.id])
    .filter((draft): draft is GapDraft => Boolean(draft?.answer.trim())),
);

const invalidDrafts = computed(() =>
  activeDrafts.value.filter((draft) => !draftValid(draft)),
);

const canSubmit = computed(
  () => !submitting.value && invalidDrafts.value.length === 0,
);

const submitLabel = computed(() => {
  if (phase.value === "rewrite") return "正在生成终稿…";
  if (phase.value === "supplements") return "正在保存补充…";
  return "提交补充并生成终稿";
});

function toUiError(error: unknown): UiError {
  if (error instanceof ApiError) {
    return { code: error.code, text: error.message };
  }
  return { code: "", text: messageOf(error) };
}

function draftValid(draft: GapDraft): boolean {
  if (!draft.answer.trim()) return true;
  if (draft.targetType !== "new_experience") return true;
  const item = draft.newExperience;
  return Boolean(
    item.company.trim() &&
      item.title.trim() &&
      item.start.trim() &&
      item.end.trim() &&
      draft.confirmedTrue,
  );
}

function existingFor(gap: Gap): { quote: string; section: string } | null {
  return existingByRequirement.value.get(gap.requirement.trim()) ?? null;
}

function initDrafts(detail: SessionDetail): void {
  const loaded = report.value;
  if (!loaded) return;
  const saved = detail.supplements ?? [];
  const next: Record<string, GapDraft> = {};
  for (const gap of loaded.gaps) {
    const draft = emptyDraft();
    const previous = saved.find((item) => item.gap_id === gap.id);
    if (previous) {
      draft.answer = previous.answer;
      draft.confirmedTrue = previous.confirmed_true;
      if (previous.target?.type === "new_experience") {
        draft.targetType = "new_experience";
        if (previous.target.new_experience) {
          draft.newExperience = {
            ...draft.newExperience,
            ...previous.target.new_experience,
            bullets: [...previous.target.new_experience.bullets],
          };
        }
      } else if (previous.target?.type === "skill") {
        draft.targetType = "skill";
      }
    }
    next[gap.id] = draft;
  }
  drafts.value = next;
  globalAnswer.value =
    saved.find((item) => item.gap_id === "global")?.answer ?? "";
}

function buildItems(): SupplementIn[] {
  const items: SupplementIn[] = [];
  for (const gap of sortedGaps.value) {
    const draft = drafts.value[gap.id];
    const answer = draft?.answer.trim() ?? "";
    if (!draft || !answer) continue;

    let target: SupplementTarget;
    if (draft.targetType === "new_experience") {
      const item = draft.newExperience;
      target = {
        type: "new_experience",
        ref: null,
        new_experience: {
          company: item.company.trim(),
          title: item.title.trim(),
          start: item.start.trim(),
          end: item.end.trim(),
          bullets: item.bullets.map((line) => line.trim()).filter(Boolean),
        },
      };
    } else {
      target = { type: draft.targetType, ref: null, new_experience: null };
    }

    items.push({
      gap_id: gap.id,
      answer,
      source: "user",
      target,
      // Only confirmed supplements enter the rewrite evidence; answers on this
      // page are the user's own statements, so they are confirmed by submitting.
      confirmed_true: true,
    });
  }

  const global = globalAnswer.value.trim();
  if (global) {
    items.push({
      gap_id: "global",
      answer: global,
      source: "user",
      target: { type: "existing", ref: null, new_experience: null },
      confirmed_true: true,
    });
  }
  return items;
}

async function load(): Promise<void> {
  loading.value = true;
  loadError.value = null;
  stale.value = false;
  try {
    report.value = null;
    const detail = await store.fetchSession(props.id);
    report.value = await store.fetchReport(props.id);
    initDrafts(detail);
  } catch (error) {
    if (error instanceof ApiError && error.code === "stale") {
      stale.value = true;
    } else {
      loadError.value = toUiError(error);
    }
  } finally {
    loading.value = false;
  }
}

async function submit(): Promise<void> {
  if (!canSubmit.value) return;
  submitError.value = null;
  submitting.value = true;
  phase.value = "supplements";
  try {
    const items = buildItems();
    await store.saveSupplements(props.id, items);
    phase.value = "rewrite";
    await store.rewrite(props.id);
    await router.push({ name: "final", params: { id: props.id } });
  } catch (error) {
    submitError.value = toUiError(error);
  } finally {
    submitting.value = false;
    phase.value = "idle";
  }
}

onMounted(load);
</script>

<template>
  <section>
    <header class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <p class="text-[12.5px] tabular-nums text-ink-faint">会话 {{ id }}</p>
        <h1 class="page-title mt-2">{{ title }}</h1>
      </div>
      <RouterLink to="/" class="btn-quiet">返回分析记录</RouterLink>
    </header>

    <StepNav v-if="current" :status="current.status" class="mt-8" />

    <p v-if="loading" class="mt-10 text-[13.5px] text-ink-faint" role="status">
      正在读取分析报告…
    </p>

    <div v-else-if="stale" class="mt-10 border-y border-rule px-6 py-12 text-center">
      <p class="text-[12.5px] text-ink-faint">报告已过期</p>
      <h2 class="mt-3 font-display text-xl leading-snug text-ink">
        请先重新分析
      </h2>
      <p class="mx-auto mt-3 max-w-md text-pretty text-[13.5px] leading-7 text-ink-soft">
        简历、JD 或补充信息发生变化后，旧报告不再适用。回到分析步骤重新运行一次，就能看到最新结果。
      </p>
      <RouterLink :to="sessionPath" class="btn-primary mt-7">
        返回重新分析
      </RouterLink>
    </div>

    <div v-else-if="loadError" class="mt-8">
      <p class="error-note" role="alert">
        <span class="block">{{ loadError.text }}</span>
        <span v-if="loadError.code" class="mt-1 block text-[11.5px] opacity-80">
          错误码：{{ loadError.code }}
        </span>
      </p>
      <p class="mt-5">
        <RouterLink :to="sessionPath" class="btn-quiet">返回分析步骤</RouterLink>
      </p>
    </div>

    <template v-else-if="report">
      <div class="mt-8 grid gap-5 md:grid-cols-2">
        <ScoreCard title="过筛概率" tone="screen" :lens="report.screening" />
        <ScoreCard
          title="面试竞争力"
          tone="compete"
          :lens="report.competitiveness"
        />
      </div>

      <div v-if="report.summary" class="mt-5 border-y border-rule px-1 py-5 sm:px-3">
        <h2 class="text-[12px] tracking-[0.18em] text-ink-faint">综合判断</h2>
        <p class="mt-2 max-w-3xl text-pretty font-display text-[15px] leading-7 text-ink">
          {{ report.summary }}
        </p>
      </div>

      <section class="mt-12">
        <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h2 class="font-display text-xl leading-snug text-ink">匹配点</h2>
          <span class="text-[12.5px] text-ink-faint">
            每条都引用简历原文，可以逐条核对。
          </span>
        </div>
        <MatchList class="mt-4" :matches="report.matches" />
      </section>

      <section class="mt-12">
        <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h2 class="font-display text-xl leading-snug text-ink">
            缺口与补充
            <span class="text-[15px] text-ink-faint">（{{ sortedGaps.length }} 项）</span>
          </h2>
          <span class="text-[12.5px] text-ink-faint">
            只写真实发生过的；没有就留空，未补充项仍算缺口。
          </span>
        </div>

        <p
          v-if="!sortedGaps.length"
          class="mt-4 border-y border-rule px-5 py-8 text-[13px] text-ink-faint"
        >
          这次没有发现明显缺口，可以直接生成终稿。
        </p>

        <div v-else class="mt-4 space-y-4">
          <GapCard
            v-for="gap in sortedGaps"
            :key="gap.id"
            :gap="gap"
            :model-value="drafts[gap.id] ?? emptyDraft()"
            :existing="existingFor(gap)"
            :disabled="submitting"
            @update:model-value="drafts[gap.id] = $event"
          />
        </div>

        <div class="mt-8 border-t border-rule pt-6">
          <label for="global-supplement" class="label block">
            还有哪些没列到的相关经历？
          </label>
          <p class="hint">
            漏写的项目、技能或成果都可以放在这里，会作为补充交给改写。只写真实发生过的。
          </p>
          <textarea
            id="global-supplement"
            v-model="globalAnswer"
            rows="4"
            class="mt-3 w-full border border-rule bg-surface px-4 py-3 text-[13.5px] leading-6 text-ink placeholder:text-ink-faint focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
            :disabled="submitting"
            placeholder="例如：做过一次跨部门的对账自动化，把每月对账时间从两天压到半天。"
          ></textarea>
        </div>
      </section>

      <div class="mt-10 border-t border-rule pt-8">
        <p v-if="invalidDrafts.length" class="error-note mb-5" role="alert">
          有新增经历还没有填完整：需要公司、职位、开始与结束时间，并勾选确认。
        </p>
        <p v-if="submitError" class="error-note mb-5" role="alert">
          <span class="block">{{ submitError.text }}</span>
          <span v-if="submitError.code" class="mt-1 block text-[11.5px] opacity-80">
            错误码：{{ submitError.code }}
          </span>
          <RouterLink
            v-if="submitError.code === 'stale'"
            :to="sessionPath"
            class="mt-2 inline-block underline underline-offset-4"
          >
            返回重新分析
          </RouterLink>
        </p>

        <div class="flex flex-wrap items-center gap-x-5 gap-y-3">
          <button
            type="button"
            class="btn-primary"
            :disabled="!canSubmit"
            @click="submit"
          >
            {{ submitLabel }}
          </button>
          <span class="text-[12.5px] leading-5 text-ink-faint">
            提交后生成终稿；未补充的缺口会保留在报告里。
          </span>
        </div>

        <p
          v-if="submitting"
          class="notice mt-5"
          role="status"
        >
          {{
            phase === "rewrite"
              ? "正在改写简历并生成终稿，模型调用可能需要几十秒，请不要关闭页面。"
              : "正在保存补充…"
          }}
        </p>

        <p v-if="report && current?.optimized" class="mt-5 text-[12.5px] text-ink-faint">
          这个会话已有终稿版本，提交会生成新版本：
          <RouterLink :to="finalPath" class="underline underline-offset-4 hover:text-ink">
            查看当前终稿
          </RouterLink>
        </p>
      </div>
    </template>
  </section>
</template>
