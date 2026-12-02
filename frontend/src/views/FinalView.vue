<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { RouterLink } from "vue-router";

import { ApiError, messageOf } from "../api/client";
import type { FactCheckClaim, SessionDetail } from "../api/types";
import ClaimList from "../components/ClaimList.vue";
import ErrorNote from "../components/ErrorNote.vue";
import LoadingState from "../components/LoadingState.vue";
import ResumePreview from "../components/ResumePreview.vue";
import StepNav from "../components/StepNav.vue";
import { exportEnabled, unsupportedClaimCount } from "../lib/exportGate";
import { useSessionStore } from "../stores/session";

interface UiError {
  code: string;
  text: string;
}

interface PatchPayload {
  path: (string | number)[];
  value: string | null;
}

interface ClaimRequest {
  claim: FactCheckClaim;
  action: "modify" | "delete";
}

type Phase = "idle" | "fact-check" | "rewrite" | "edit" | "acknowledge";
type Action = Exclude<Phase, "idle">;

const props = defineProps<{ id: string }>();
const store = useSessionStore();

const CHANGE_TYPE_LABELS: Record<string, string> = {
  rewrite: "改写",
  reorder: "调整顺序",
  keyword: "补关键词",
  trim: "删减",
  add_from_user: "用户补充",
};

const loading = ref(true);
const loadError = ref<UiError | null>(null);
const missingOptimized = ref(false);

const phase = ref<Phase>("idle");
const actionError = ref<UiError | null>(null);
const lastAction = ref<Action | null>(null);
const lastPatch = ref<PatchPayload | null>(null);
const activeClaim = ref<ClaimRequest | null>(null);
const claimListKey = ref(0);

const exporting = ref<"docx" | "pdf" | null>(null);
const exportError = ref<UiError | null>(null);
const exportIssues = ref<FactCheckClaim[]>([]);
const exportAcknowledged = ref(false);

const current = computed<SessionDetail | null>(() =>
  store.current && store.current.id === props.id ? store.current : null,
);
const optimized = computed(() => current.value?.optimized ?? null);
const factCheck = computed(() => current.value?.fact_check ?? null);
const claims = computed<FactCheckClaim[]>(() => factCheck.value?.claims ?? []);
const running = computed(() => phase.value !== "idle");

// Remount the claim list whenever the check changes so its local acknowledge
// checkbox can never outlive the result it was checked against.
const claimListRenderKey = computed(() => {
  const check = factCheck.value;
  const signature = check
    ? check.claims.map((claim) => `${claim.status}:${claim.claim}`).join("\u0001")
    : "none";
  return `${check?.acknowledged_at ?? "unacked"}|${signature}|${claimListKey.value}`;
});

const counts = computed(() => {
  const list = claims.value;
  const summary = factCheck.value?.summary ?? {};
  return {
    supported:
      summary.supported ?? list.filter((claim) => claim.status === "supported").length,
    derived:
      summary.derived ?? list.filter((claim) => claim.status === "derived").length,
    unsupported: unsupportedClaimCount(factCheck.value),
  };
});

const title = computed(() => {
  const value = current.value?.title ?? "";
  return value.trim() || "终稿";
});
const sessionPath = computed(
  () => `/sessions/${encodeURIComponent(props.id)}`,
);
const reportPath = computed(
  () => `/sessions/${encodeURIComponent(props.id)}/report`,
);
const interviewPath = computed(
  () => `/sessions/${encodeURIComponent(props.id)}/interview`,
);
const printPath = computed(
  () => `/api/sessions/${encodeURIComponent(props.id)}/resume/print`,
);

const canExport = computed(() =>
  exportEnabled({
    hasOptimized: Boolean(optimized.value),
    factCheck: factCheck.value,
    running: running.value,
    exporting: exporting.value !== null,
  }),
);

const exportHint = computed(() => {
  if (!optimized.value) return "还没有生成终稿，暂时不能导出。";
  if (!factCheck.value) return "请先完成事实核对，再导出简历。";
  if (running.value) return "正在调用模型，请等当前操作完成后再导出。";
  if (counts.value.unsupported > 0 && !factCheck.value.acknowledged_at) {
    return `还有 ${counts.value.unsupported} 条无依据内容：修改、删除或确认知情后才能导出。`;
  }
  return "";
});

const exportErrorMessage = computed(() => {
  const error = exportError.value;
  if (!error) return "";
  if (error.code === "stale") return "请先重新分析。";
  if (error.code === "pdf_unavailable") {
    return "当前环境无法生成 PDF，请改用打印页另存为 PDF。";
  }
  return error.text;
});

function toUiError(error: unknown): UiError {
  if (error instanceof ApiError) {
    return { code: error.code, text: error.message };
  }
  return { code: "", text: messageOf(error) };
}

function typeLabel(type: string): string {
  return CHANGE_TYPE_LABELS[type] ?? type;
}

function asClaims(issues: unknown[]): FactCheckClaim[] {
  const result: FactCheckClaim[] = [];
  for (const issue of issues) {
    if (typeof issue !== "object" || issue === null) continue;
    const item = issue as Partial<FactCheckClaim>;
    if (typeof item.claim !== "string") continue;
    result.push({
      claim: item.claim,
      section: typeof item.section === "string" ? item.section : "",
      status: "unsupported",
      evidence: typeof item.evidence === "string" ? item.evidence : "",
      note: typeof item.note === "string" ? item.note : "",
    });
  }
  return result;
}

async function runFactCheck(force = false): Promise<void> {
  if (running.value) return;
  if (!force && factCheck.value) return;
  actionError.value = null;
  exportError.value = null;
  exportIssues.value = [];
  exportAcknowledged.value = false;
  lastAction.value = "fact-check";
  phase.value = "fact-check";
  try {
    await store.factCheck(props.id);
    lastAction.value = null;
  } catch (error) {
    actionError.value = toUiError(error);
  } finally {
    phase.value = "idle";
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
    // The rewrite endpoint invalidates the previous check, so a fresh final
    // view without one starts the check automatically instead of showing a
    // dead export gate.
    if (!detail.fact_check) {
      await runFactCheck(true);
    }
  } catch (error) {
    loadError.value = toUiError(error);
  } finally {
    loading.value = false;
  }
}

async function regenerate(): Promise<void> {
  if (running.value) return;
  actionError.value = null;
  exportError.value = null;
  exportIssues.value = [];
  exportAcknowledged.value = false;
  activeClaim.value = null;
  phase.value = "rewrite";
  lastAction.value = "rewrite";
  try {
    await store.rewrite(props.id);
    // The new version has no check yet; run it now so this page stays usable.
    lastAction.value = "fact-check";
    await store.factCheck(props.id);
    lastAction.value = null;
    lastPatch.value = null;
  } catch (error) {
    actionError.value = toUiError(error);
  } finally {
    phase.value = "idle";
  }
}

async function acknowledge(): Promise<void> {
  if (running.value) return;
  actionError.value = null;
  phase.value = "acknowledge";
  lastAction.value = "acknowledge";
  try {
    await store.acknowledgeFactCheck(props.id);
    lastAction.value = null;
    exportError.value = null;
    exportIssues.value = [];
    exportAcknowledged.value = false;
  } catch (error) {
    actionError.value = toUiError(error);
  } finally {
    phase.value = "idle";
    // Remount the claim list so its local checkbox reflects the new state
    // instead of staying checked after a failed acknowledgment.
    claimListKey.value += 1;
  }
}

function onClaimEdit(
  claim: FactCheckClaim,
  action: "modify" | "delete" = "modify",
): void {
  if (running.value) return;
  // A fresh object makes the preview's watcher fire even when the same row is
  // clicked twice.
  activeClaim.value = { claim: { ...claim }, action };
}

async function onPatch(payload: PatchPayload): Promise<void> {
  if (running.value) return;
  actionError.value = null;
  // The old export error listed claims from the text that was just edited.
  exportError.value = null;
  exportIssues.value = [];
  exportAcknowledged.value = false;
  lastAction.value = "edit";
  lastPatch.value = payload;
  activeClaim.value = null;
  phase.value = "edit";
  try {
    await store.patchOptimized(props.id, payload.path, payload.value);
    // PATCH deletes the current fact check server-side; re-run it immediately.
    lastAction.value = "fact-check";
    await store.factCheck(props.id);
    lastAction.value = null;
    lastPatch.value = null;
  } catch (error) {
    actionError.value = toUiError(error);
  } finally {
    phase.value = "idle";
  }
}

function retryLastAction(): void {
  if (lastAction.value === "fact-check") {
    void runFactCheck(true);
  } else if (lastAction.value === "rewrite") {
    void regenerate();
  } else if (lastAction.value === "edit" && lastPatch.value) {
    void onPatch(lastPatch.value);
  } else if (lastAction.value === "acknowledge") {
    void acknowledge();
  }
}

async function readExportError(response: Response): Promise<ApiError> {
  let body: unknown = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }
  const envelope = (
    body as {
      error?: { code?: unknown; message?: unknown; issues?: unknown };
    }
  )?.error;
  const code =
    typeof envelope?.code === "string" && envelope.code
      ? envelope.code
      : "http_error";
  const message =
    typeof envelope?.message === "string" && envelope.message
      ? envelope.message
      : `导出失败（${response.status}）。`;
  const issues = Array.isArray(envelope?.issues) ? envelope.issues : [];
  return new ApiError(response.status, code, message, issues);
}

function filenameFromDisposition(
  header: string | null,
  fallback: string,
): string {
  if (!header) return fallback;
  const encoded = /filename\*=UTF-8''([^;]+)/i.exec(header);
  if (encoded) {
    try {
      return decodeURIComponent(encoded[1]);
    } catch {
      // Fall through to the plain filename or the fallback.
    }
  }
  const plain = /filename="?([^";]+)"?/i.exec(header);
  return plain ? plain[1] : fallback;
}

async function downloadExport(format: "docx" | "pdf"): Promise<void> {
  if (!canExport.value) return;
  exportError.value = null;
  exportIssues.value = [];
  exportAcknowledged.value = false;
  exporting.value = format;
  try {
    const response = await fetch(
      `/api/sessions/${encodeURIComponent(props.id)}/export?format=${format}`,
    );
    if (!response.ok) {
      const error = await readExportError(response);
      exportError.value = { code: error.code, text: error.message };
      if (error.code === "unsupported_claims") {
        exportIssues.value = asClaims(error.issues);
      }
      return;
    }
    const blob = await response.blob();
    const filename = filenameFromDisposition(
      response.headers.get("Content-Disposition"),
      `简历.${format}`,
    );
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  } catch {
    exportError.value = {
      code: "network_error",
      text: "无法连接到本地服务，请确认后端已经启动。",
    };
  } finally {
    exporting.value = null;
  }
}

async function onExportAcknowledge(event: Event): Promise<void> {
  const checked =
    event.target instanceof HTMLInputElement ? event.target.checked : false;
  exportAcknowledged.value = checked;
  if (!checked) return;
  await acknowledge();
  if (actionError.value || !factCheck.value?.acknowledged_at) {
    exportAcknowledged.value = false;
  }
}

onMounted(load);
</script>

<template>
  <section>
    <header class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <p class="eyebrow">终稿</p>
        <h1 class="page-title mt-2">{{ title }}</h1>
      </div>
      <div class="flex flex-wrap items-center gap-x-5 gap-y-2">
        <RouterLink :to="reportPath" class="btn-quiet">返回报告与补充</RouterLink>
        <RouterLink :to="interviewPath" class="btn-quiet">面试准备</RouterLink>
      </div>
    </header>

    <StepNav v-if="current" :status="current.status" class="mt-8" />

    <LoadingState v-if="loading" label="正在读取终稿…" :lines="4" />

    <ErrorNote
      v-else-if="loadError"
      class="mt-8"
      :message="loadError.text"
      :code="loadError.code"
      retry-label="重试"
      @retry="load"
    >
      <RouterLink :to="reportPath" class="btn-quiet">返回报告与补充</RouterLink>
    </ErrorNote>

    <div
      v-else-if="missingOptimized"
      class="mt-10 border-y border-rule px-6 py-12 text-center"
    >
      <p class="text-[12.5px] text-ink-faint">还没有终稿</p>
      <h2 class="mt-3 font-display text-xl leading-snug text-ink">
        请先提交补充并生成终稿
      </h2>
      <p class="mx-auto mt-3 max-w-md text-pretty text-[13.5px] leading-7 text-ink-soft">
        回到报告页填写缺口补充后生成终稿，终稿页才能做事实核对与导出。
      </p>
      <RouterLink :to="reportPath" class="btn-primary mt-7">返回报告与补充</RouterLink>
    </div>

    <template v-else-if="optimized">
      <div class="mt-8 flex flex-wrap items-center justify-between gap-x-5 gap-y-3 border-y border-rule py-4">
        <div>
          <p class="text-[12.5px] text-ink-faint">终稿版本 v{{ optimized.version }}</p>
          <p class="mt-1 max-w-2xl text-pretty text-[13px] leading-6 text-ink-soft">
            事实核对逐条判断改写稿里的表述；无依据内容处理完或确认知情后，导出闸门才会放行。
          </p>
        </div>
        <button
          type="button"
          class="btn-primary"
          :disabled="running"
          :aria-busy="phase === 'rewrite'"
          @click="regenerate"
        >
          {{ phase === "rewrite" ? "正在重新生成…" : "重新生成" }}
        </button>
      </div>

      <p v-if="phase === 'fact-check'" class="notice mt-4" role="status">
        正在核对事实，模型调用可能需要几十秒，请不要关闭页面。
      </p>
      <p v-else-if="phase === 'rewrite'" class="notice mt-4" role="status">
        正在重新生成终稿，随后会自动重新核对事实。
      </p>
      <p v-else-if="phase === 'edit'" class="notice mt-4" role="status">
        正在保存修改并重新核对事实。
      </p>
      <p v-else-if="phase === 'acknowledge'" class="notice mt-4" role="status">
        正在记录你的确认…
      </p>

      <ErrorNote
        v-if="actionError"
        class="mt-4"
        :message="actionError.text"
        :code="actionError.code"
        :retry-label="lastAction ? '重试' : ''"
        @retry="retryLastAction"
      />

      <section class="mt-8 border-y border-rule py-5">
        <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h2 class="font-display text-xl leading-snug text-ink">事实核对</h2>
          <span v-if="factCheck?.repaired" class="text-[12px] text-ink-faint">
            已自动修复一轮，仍请逐条确认
          </span>
        </div>

        <div
          v-if="factCheck"
          class="mt-4 grid grid-cols-3 gap-3 sm:max-w-md"
          role="group"
          aria-label="事实核对统计"
          aria-live="polite"
        >
          <div class="border border-rule px-3 py-2">
            <p class="font-display text-xl tabular-nums text-ink">
              {{ counts.supported }}
            </p>
            <p class="flex items-center gap-1.5 text-[12px] text-ink-faint">
              <span class="h-1.5 w-1.5 rounded-full bg-accent" aria-hidden="true"></span>
              支持
            </p>
          </div>
          <div class="border border-rule px-3 py-2">
            <p class="font-display text-xl tabular-nums text-ink">
              {{ counts.derived }}
            </p>
            <p class="flex items-center gap-1.5 text-[12px] text-ink-faint">
              <span class="h-1.5 w-1.5 rounded-full bg-ink-soft" aria-hidden="true"></span>
              推断
            </p>
          </div>
          <div
            class="border px-3 py-2"
            :class="counts.unsupported > 0 ? 'border-danger' : 'border-rule'"
          >
            <p
              class="font-display text-xl tabular-nums"
              :class="counts.unsupported > 0 ? 'text-danger' : 'text-ink'"
            >
              {{ counts.unsupported }}
            </p>
            <p class="flex items-center gap-1.5 text-[12px] text-ink-faint">
              <span
                class="h-1.5 w-1.5 rounded-full"
                :class="counts.unsupported > 0 ? 'bg-danger' : 'bg-rule-strong'"
                aria-hidden="true"
              ></span>
              无依据
            </p>
          </div>
        </div>
        <p v-else class="mt-3 text-[13px] text-ink-faint">
          还没有事实核对结果。
        </p>

        <p v-if="factCheck?.acknowledged_at" class="notice mt-4">
          你已确认知情：当前的无依据内容仍会按原文导出。
        </p>
      </section>

      <section v-if="factCheck" class="mt-10">
        <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h2 class="font-display text-xl leading-snug text-ink">逐条核对</h2>
          <span class="text-[12.5px] text-ink-faint">
            修改或删除后会立即重新核对事实。
          </span>
        </div>
        <ClaimList
          :key="claimListRenderKey"
          class="mt-4"
          :claims="claims"
          :busy="running"
          @edit="onClaimEdit"
          @acknowledge="acknowledge"
        />
      </section>
      <div v-else-if="!running" class="notice mt-6" role="status">
        <span class="block">事实核对还没有完成。</span>
        <button
          type="button"
          class="btn-quiet mt-1"
          @click="runFactCheck(true)"
        >
          重新核对
        </button>
      </div>

      <section class="mt-12">
        <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h2 class="font-display text-xl leading-snug text-ink">终稿预览</h2>
          <span class="text-[12.5px] text-ink-faint">
            所有内容都是普通文本，不渲染 HTML。
          </span>
        </div>
        <p v-if="counts.unsupported > 0" class="hint">
          预览中标红「修改」的内容属于无依据表述，可以直接内联编辑或删除。
        </p>
        <ResumePreview
          class="mt-4"
          :resume="optimized.resume"
          :claims="claims"
          :active-claim="activeClaim"
          :disabled="running"
          @patch="onPatch"
        />
      </section>

      <section v-if="optimized.change_log.length" class="mt-12">
        <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h2 class="font-display text-xl leading-snug text-ink">改写记录</h2>
          <span class="text-[12.5px] text-ink-faint">每处改动都保留原文与原因。</span>
        </div>
        <ol class="mt-4 divide-y divide-rule border-y border-rule">
          <li
            v-for="(change, index) in optimized.change_log"
            :key="index"
            class="px-1 py-5 sm:px-3"
          >
            <div class="flex flex-wrap items-center gap-x-3 gap-y-1 text-[11.5px]">
              <span class="border border-rule-strong px-2 py-0.5 text-ink-soft">
                {{ typeLabel(change.type) }}
              </span>
              <span v-if="change.section" class="text-ink-faint">
                {{ change.section }}
              </span>
            </div>
            <p v-if="change.before" class="mt-2 text-[13px] leading-6 text-ink-faint">
              原文：{{ change.before }}
            </p>
            <p v-if="change.after" class="mt-1 text-[13px] leading-6 text-ink">
              改为：{{ change.after }}
            </p>
            <p v-if="change.reason" class="mt-1 text-[12.5px] leading-6 text-ink-soft">
              原因：{{ change.reason }}
            </p>
          </li>
        </ol>
      </section>
      <p v-else class="mt-8 text-[12.5px] text-ink-faint">
        这次改写没有记录具体改动。
      </p>

      <section class="mt-12 border-t border-rule pt-8">
        <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h2 class="font-display text-xl leading-snug text-ink">导出</h2>
          <span class="text-[12.5px] text-ink-faint">
            导出闸门由后端强制执行，前端无法绕过。
          </span>
        </div>
        <div class="mt-4 flex flex-wrap items-center gap-x-4 gap-y-3">
          <button
            type="button"
            class="btn-primary"
            :disabled="!canExport"
            :aria-busy="exporting === 'docx'"
            @click="downloadExport('docx')"
          >
            {{ exporting === "docx" ? "正在生成…" : "下载 DOCX" }}
          </button>
          <button
            type="button"
            class="btn-secondary"
            :disabled="!canExport"
            :aria-busy="exporting === 'pdf'"
            @click="downloadExport('pdf')"
          >
            {{ exporting === "pdf" ? "正在生成…" : "下载 PDF" }}
          </button>
          <a
            :href="printPath"
            target="_blank"
            rel="noopener"
            class="btn-quiet"
          >
            打印页 / 另存为 PDF
          </a>
        </div>
        <p class="hint">DOCX 兼容多数招聘系统；PDF 适合直接投递或存档。</p>
        <p v-if="exportHint" class="hint">{{ exportHint }}</p>
        <p v-if="exporting" class="notice mt-4" role="status">
          正在生成 {{ exporting.toUpperCase() }} 文件，请稍候。
        </p>

        <div v-if="exportError" class="error-note mt-4" role="alert">
          <p>{{ exportErrorMessage }}</p>

          <div
            v-if="exportError.code === 'unsupported_claims'"
            class="mt-3 border-t border-danger/30 pt-3"
          >
            <p class="text-[12.5px] font-medium">未确认的无依据内容：</p>
            <ul v-if="exportIssues.length" class="mt-1 list-disc space-y-1 pl-5">
              <li v-for="(issue, index) in exportIssues" :key="index">
                {{ issue.claim }}
                <span v-if="issue.section" class="opacity-80">· {{ issue.section }}</span>
              </li>
            </ul>
            <p v-else class="mt-1">
              服务端没有返回具体条目，请在下方「逐条核对」中查看。
            </p>
            <label class="mt-2 flex items-start gap-2 text-[13px] leading-6 text-ink-soft">
              <input
                :checked="exportAcknowledged"
                type="checkbox"
                class="mt-1.5 accent-accent"
                :disabled="running"
                @change="onExportAcknowledge"
              />
              <span>我知道这些内容没有出处</span>
            </label>
          </div>

          <button
            v-if="exportError.code === 'fact_check_required'"
            type="button"
            class="note-action mt-2"
            :disabled="running"
            @click="runFactCheck(true)"
          >
            重新核对事实
          </button>

          <a
            v-if="exportError.code === 'pdf_unavailable'"
            :href="printPath"
            target="_blank"
            rel="noopener"
            class="note-action mt-2"
          >
            打开打印页
          </a>

          <RouterLink
            v-if="exportError.code === 'stale'"
            :to="sessionPath"
            class="note-action mt-2"
          >
            返回重新分析
          </RouterLink>
        </div>
      </section>
    </template>
  </section>
</template>
