<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { RouterLink, useRouter } from "vue-router";

import { messageOf } from "../api/client";
import type { SessionStatus, SessionSummary } from "../api/types";
import ErrorNote from "../components/ErrorNote.vue";
import LoadingState from "../components/LoadingState.vue";
import { useSessionStore } from "../stores/session";

const store = useSessionStore();
const router = useRouter();

const statusLabels: Record<SessionStatus, string> = {
  created: "待上传简历",
  resume_ready: "简历已就绪",
  jd_ready: "岗位已就绪",
  context_ready: "待分析",
  analyzed: "已分析",
  supplemented: "已补充",
  rewritten: "已改写",
  checked: "已核对",
  prepped: "面试准备",
};

const pastIntake = new Set<SessionStatus>([
  "analyzed",
  "supplemented",
  "rewritten",
  "checked",
  "prepped",
]);

const dateFormatter = new Intl.DateTimeFormat("zh-CN", {
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
});

type ConfirmTarget = SessionSummary | "all" | null;

const pageError = ref("");
const loaded = ref(false);
const creating = ref(false);
const confirmTarget = ref<ConfirmTarget>(null);
const confirmDialog = ref<HTMLDialogElement | null>(null);
const confirmBusy = ref(false);
const confirmError = ref("");

const confirmHeading = computed(() => {
  if (confirmTarget.value === "all") return "清空全部数据？";
  return "删除这条分析？";
});

const confirmBody = computed(() => {
  const target = confirmTarget.value;
  if (target === null) return "";
  if (target === "all") {
    return "所有分析记录、简历、报告和导出文件都会被删除，无法恢复。";
  }
  return `「${displayTitle(target)}」及其简历、报告和导出文件都会被删除，无法恢复。`;
});

const confirmLabel = computed(() =>
  confirmTarget.value === "all" ? "清空全部" : "删除",
);

watch(confirmTarget, (target) => {
  const dialog = confirmDialog.value;
  if (!dialog) return;
  if (target !== null && !dialog.open) {
    dialog.showModal();
  } else if (target === null && dialog.open) {
    dialog.close();
  }
});

onMounted(load);

async function load(): Promise<void> {
  pageError.value = "";
  try {
    await store.fetchSessions();
  } catch (error) {
    pageError.value = messageOf(error);
  } finally {
    loaded.value = true;
  }
}

async function createSession(): Promise<void> {
  pageError.value = "";
  creating.value = true;
  try {
    const detail = await store.createSession();
    await router.push({ name: "session", params: { id: detail.id } });
  } catch (error) {
    pageError.value = messageOf(error);
  } finally {
    creating.value = false;
  }
}

function askDelete(session: SessionSummary): void {
  confirmError.value = "";
  confirmTarget.value = session;
}

function askClear(): void {
  confirmError.value = "";
  confirmTarget.value = "all";
}

function closeConfirm(): void {
  if (!confirmBusy.value) {
    confirmTarget.value = null;
  }
}

function onDialogClose(): void {
  confirmTarget.value = null;
}

function onDialogClick(event: MouseEvent): void {
  // Clicking the backdrop (the dialog element itself, outside the form) closes.
  if (event.target === confirmDialog.value) closeConfirm();
}

async function confirmDelete(): Promise<void> {
  const target = confirmTarget.value;
  if (target === null) return;
  confirmBusy.value = true;
  confirmError.value = "";
  try {
    if (target === "all") {
      await store.clearAll();
    } else {
      await store.deleteSession(target.id);
    }
    confirmTarget.value = null;
  } catch (error) {
    confirmError.value = messageOf(error);
  } finally {
    confirmBusy.value = false;
  }
}

function displayTitle(session: SessionSummary): string {
  return session.title.trim() || "未命名分析";
}

function formatDate(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : dateFormatter.format(date);
}
</script>

<template>
  <section>
    <div class="flex flex-wrap items-end justify-between gap-6">
      <div>
        <h1 class="page-title">分析记录</h1>
        <p class="mt-3 max-w-md text-pretty text-[13.5px] leading-7 text-ink-soft">
          每一次分析都留在这里。继续未完成的，或删掉不再需要的。
        </p>
      </div>
      <button
        type="button"
        class="btn-primary"
        :disabled="creating"
        :aria-busy="creating"
        @click="createSession"
      >
        {{ creating ? "正在创建…" : "新建分析" }}
      </button>
    </div>

    <ErrorNote
      v-if="pageError"
      class="mt-8"
      :message="pageError"
      retry-label="重试"
      @retry="load"
    />

    <LoadingState v-if="!loaded" label="正在读取分析记录…" :lines="4" />

    <ul
      v-else-if="store.sessions.length"
      class="mt-10 divide-y divide-rule border-y border-rule"
    >
      <li v-for="session in store.sessions" :key="session.id">
        <div
          class="group -mx-3 flex items-start justify-between gap-5 px-3 py-4 transition-colors hover:bg-paper-deep focus-within:bg-paper-deep"
        >
          <RouterLink
            :to="{ name: 'session', params: { id: session.id } }"
            class="min-w-0 flex-1 py-1"
          >
            <span class="flex flex-wrap items-baseline gap-x-3 gap-y-1">
              <span
                class="font-display text-[17px] leading-snug text-ink transition-colors group-hover:text-accent"
              >
                {{ displayTitle(session) }}
              </span>
              <span class="inline-flex items-center gap-1.5 text-[12px] text-ink-faint">
                <span
                  class="h-1.5 w-1.5 rounded-full"
                  :class="pastIntake.has(session.status) ? 'bg-accent' : 'bg-rule-strong'"
                  aria-hidden="true"
                ></span>
                {{ statusLabels[session.status] }}
              </span>
            </span>
            <span class="mt-1.5 block text-[12.5px] tabular-nums text-ink-faint">
              {{ formatDate(session.updated_at) }}
            </span>
          </RouterLink>
          <button
            type="button"
            class="btn-danger mt-2 shrink-0"
            :aria-label="`删除「${displayTitle(session)}」`"
            @click="askDelete(session)"
          >
            <svg
              class="h-3.5 w-3.5"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              aria-hidden="true"
            >
              <path
                d="M4 7h16M10 11v6m4-6v6M5 7l1 13h12l1-13M9 7V4h6v3"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
            删除
          </button>
        </div>
      </li>
    </ul>

    <div
      v-else-if="!pageError"
      class="mt-10 border-y border-rule px-6 py-14 text-center"
    >
      <h2 class="font-display text-xl leading-snug text-ink">还没有分析记录</h2>
      <p class="mx-auto mt-3 max-w-md text-pretty text-[13.5px] leading-7 text-ink-soft">
        上传一份简历，粘贴目标岗位的 JD，先看清它离这个岗位还有多远。
      </p>
      <button
        type="button"
        class="btn-primary mt-7"
        :disabled="creating"
        :aria-busy="creating"
        @click="createSession"
      >
        新建分析
      </button>
    </div>

    <div
      v-if="store.sessions.length"
      class="mt-8 flex flex-wrap items-center justify-between gap-3"
    >
      <p class="text-[12.5px] tabular-nums text-ink-faint">
        共 {{ store.sessions.length }} 条记录
      </p>
      <button type="button" class="btn-danger" @click="askClear">清空全部数据</button>
    </div>

    <dialog
      ref="confirmDialog"
      class="w-[min(28rem,calc(100vw-2rem))] border border-rule-strong bg-paper p-0 text-ink shadow-2xl"
      aria-labelledby="confirm-title"
      aria-describedby="confirm-body"
      @close="onDialogClose"
      @click="onDialogClick"
    >
      <form class="p-6 sm:p-7" @submit.prevent="confirmDelete">
        <h2 id="confirm-title" class="font-display text-xl leading-snug">
          {{ confirmHeading }}
        </h2>
        <p id="confirm-body" class="mt-3 text-[13.5px] leading-6 text-ink-soft">
          {{ confirmBody }}
        </p>
        <ErrorNote v-if="confirmError" class="mt-4" :message="confirmError" />
        <div class="mt-7 flex items-center justify-end gap-5">
          <button
            type="button"
            class="btn-quiet"
            :disabled="confirmBusy"
            @click="closeConfirm"
          >
            取消
          </button>
          <button
            type="submit"
            class="btn-danger-solid"
            :disabled="confirmBusy"
            :aria-busy="confirmBusy"
          >
            {{ confirmBusy ? "正在删除…" : confirmLabel }}
          </button>
        </div>
      </form>
    </dialog>
  </section>
</template>
