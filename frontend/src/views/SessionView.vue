<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from "vue";
import { RouterLink, useRouter } from "vue-router";

import { ApiError, messageOf } from "../api/client";
import type { JdAnalysis, SessionDetail, SessionStatus } from "../api/types";
import ContextForm from "../components/ContextForm.vue";
import ErrorNote from "../components/ErrorNote.vue";
import JdEditor from "../components/JdEditor.vue";
import LoadingState from "../components/LoadingState.vue";
import ResumePreview from "../components/ResumePreview.vue";
import StepNav from "../components/StepNav.vue";
import UploadDropzone from "../components/UploadDropzone.vue";
import { useSessionStore } from "../stores/session";

interface UiError {
  code: string;
  text: string;
}

const props = defineProps<{ id: string }>();
const store = useSessionStore();
const router = useRouter();

// Errors that mean "this file could not be turned into text"; the paste tab is
// the documented fallback for them. Keep these aligned with the backend:
// unsupported_type / no_text_layer / unreadable come from text extraction and
// invalid_upload from upload validation (size or file name).
const PASTE_FALLBACK_CODES = new Set([
  "no_text_layer",
  "unsupported_type",
  "invalid_upload",
  "unreadable",
]);

const PARSE_STATUS_LABELS: Record<string, string> = {
  ok: "已解析",
};

const LATER_TITLES: Record<string, string> = {
  analyzed: "分析已完成",
  supplemented: "补充已保存",
  rewritten: "简历已改写",
  checked: "事实核对完成",
  prepped: "面试准备已生成",
};

const RESUME_TABS = [
  { key: "file", label: "上传文件" },
  { key: "paste", label: "粘贴文本" },
] as const;

const loadingDetail = ref(true);
const loadError = ref<UiError | null>(null);

const tab = ref<"file" | "paste">("file");
const pasteText = ref("");
const jdText = ref("");

const uploading = ref(false);
const pasting = ref(false);
const analyzingJd = ref(false);
const savingJd = ref(false);
const analyzing = ref(false);

const uploadError = ref<UiError | null>(null);
const jdRawError = ref<UiError | null>(null);
const jdSaveError = ref<UiError | null>(null);
const analysisError = ref<UiError | null>(null);

const showContext = ref(false);
const jdSavedNotice = ref(false);

const current = computed<SessionDetail | null>(() =>
  store.current && store.current.id === props.id ? store.current : null,
);
const status = computed<SessionStatus>(() => current.value?.status ?? "created");
const title = computed(() => {
  const value = current.value?.title ?? "";
  return value.trim() || "未命名分析";
});
const isIntake = computed(
  () => status.value === "created" || status.value === "resume_ready",
);
const isJdReady = computed(() => status.value === "jd_ready");
const isContextReady = computed(() => status.value === "context_ready");
const laterTitle = computed(() => LATER_TITLES[status.value] ?? "已进入下一步");
const contextSeed = computed(() => current.value?.context?.text ?? "");
const canPasteFallback = computed(
  () => uploadError.value !== null && PASTE_FALLBACK_CODES.has(uploadError.value.code),
);
const busyUploading = computed(() => uploading.value || pasting.value);
const reportPath = computed(
  () => `/sessions/${encodeURIComponent(props.id)}/report`,
);
const finalPath = computed(
  () => `/sessions/${encodeURIComponent(props.id)}/final`,
);
const interviewPath = computed(
  () => `/sessions/${encodeURIComponent(props.id)}/interview`,
);

function toUiError(error: unknown): UiError {
  if (error instanceof ApiError) {
    return { code: error.code, text: error.message };
  }
  return { code: "", text: messageOf(error) };
}

function parseStatusLabel(status: string): string {
  return PARSE_STATUS_LABELS[status] ?? status;
}

onMounted(load);

async function load(): Promise<void> {
  loadingDetail.value = true;
  loadError.value = null;
  try {
    const detail = await store.fetchSession(props.id);
    if (detail.status === "analyzed") {
      // The report is its own page; keep the wizard as the step that takes
      // the user there instead of showing a dead-end placeholder.
      await router.replace(reportPath.value);
      return;
    }
    if (
      detail.status === "supplemented" ||
      detail.status === "rewritten" ||
      detail.status === "checked"
    ) {
      await router.replace(finalPath.value);
      return;
    }
    if (detail.status === "prepped") {
      await router.replace(interviewPath.value);
      return;
    }
    if (detail.status === "jd_ready" && detail.context) {
      showContext.value = true;
    }
  } catch (error) {
    loadError.value = toUiError(error);
  } finally {
    loadingDetail.value = false;
  }
}

async function onFile(file: File): Promise<void> {
  uploadError.value = null;
  uploading.value = true;
  try {
    await store.uploadResume(props.id, file);
  } catch (error) {
    uploadError.value = toUiError(error);
  } finally {
    uploading.value = false;
  }
}

async function submitPaste(): Promise<void> {
  const text = pasteText.value.trim();
  if (!text || pasting.value) return;
  uploadError.value = null;
  pasting.value = true;
  try {
    await store.pasteResume(props.id, text);
    pasteText.value = "";
  } catch (error) {
    uploadError.value = toUiError(error);
  } finally {
    pasting.value = false;
  }
}

async function submitJd(): Promise<void> {
  const text = jdText.value.trim();
  if (!text || analyzingJd.value) return;
  jdRawError.value = null;
  analyzingJd.value = true;
  try {
    await store.analyzeJd(props.id, text);
    jdText.value = "";
  } catch (error) {
    jdRawError.value = toUiError(error);
  } finally {
    analyzingJd.value = false;
  }
}

async function saveJd(edited: JdAnalysis): Promise<void> {
  jdSaveError.value = null;
  savingJd.value = true;
  try {
    await store.updateJd(props.id, edited);
    showContext.value = true;
    jdSavedNotice.value = true;
  } catch (error) {
    jdSaveError.value = toUiError(error);
  } finally {
    savingJd.value = false;
  }
}

async function runAnalysis(text: string): Promise<void> {
  if (analyzing.value) return;
  analysisError.value = null;
  jdSavedNotice.value = false;
  analyzing.value = true;
  try {
    // Context is an analysis input: save it only when the user proceeds, then
    // run the dual-lens analysis.
    await store.saveContext(props.id, text);
    const detail = await store.analyze(props.id);
    if (detail.status === "analyzed") {
      await router.push(reportPath.value);
    }
  } catch (error) {
    analysisError.value = toUiError(error);
  } finally {
    analyzing.value = false;
  }
}

function selectTab(key: "file" | "paste"): void {
  if (busyUploading.value) return;
  tab.value = key;
}

function onTabKeydown(event: KeyboardEvent, key: "file" | "paste"): void {
  const keys = ["ArrowLeft", "ArrowRight", "Home", "End"];
  if (!keys.includes(event.key)) return;
  event.preventDefault();
  const index = RESUME_TABS.findIndex((item) => item.key === key);
  let next = index;
  if (event.key === "ArrowLeft") next = (index + RESUME_TABS.length - 1) % RESUME_TABS.length;
  if (event.key === "ArrowRight") next = (index + 1) % RESUME_TABS.length;
  if (event.key === "Home") next = 0;
  if (event.key === "End") next = RESUME_TABS.length - 1;
  const target = RESUME_TABS[next];
  selectTab(target.key);
  void nextTick(() => {
    document.getElementById(`resume-tab-${target.key}`)?.focus();
  });
}

function usePasteTab(): void {
  tab.value = "paste";
  void nextTick(() => {
    document.getElementById("resume-text")?.focus();
  });
}
</script>

<template>
  <section>
    <header class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <p class="eyebrow">分析流程</p>
        <h1 class="page-title mt-2">{{ current ? title : "分析详情" }}</h1>
      </div>
      <RouterLink to="/" class="btn-quiet">返回分析记录</RouterLink>
    </header>

    <LoadingState
      v-if="loadingDetail"
      label="正在读取这次分析…"
      :lines="3"
    />

    <ErrorNote
      v-else-if="loadError"
      class="mt-8"
      :message="loadError.text"
      :code="loadError.code"
      retry-label="重试"
      @retry="load"
    >
      <RouterLink to="/" class="btn-quiet">返回分析记录</RouterLink>
    </ErrorNote>

    <template v-else-if="current">
      <StepNav :status="status" class="mt-8" />

      <!-- ① 上传简历 / ② 粘贴 JD 原文 -->
      <div v-if="isIntake" class="mt-8">
        <h2 class="font-display text-xl leading-snug text-ink">
          {{
            status === "resume_ready" && current?.resume
              ? "第一步 · 简历已上传"
              : "第一步 · 上传简历"
          }}
        </h2>
        <p class="mt-2 max-w-2xl text-pretty text-[13.5px] leading-7 text-ink-soft">
          支持 PDF、DOCX、TXT 文件，也可以直接粘贴简历文本。文件只保存在本机。
        </p>

        <p
          v-if="status === 'resume_ready' && current?.resume"
          class="notice mt-4"
        >
          简历已就绪{{
            current.resume.original_filename
              ? `：${current.resume.original_filename}`
              : "（通过粘贴文本导入）"
          }}。需要更换简历，可以在下面重新上传或粘贴文本。
        </p>

        <div
          role="tablist"
          aria-label="简历导入方式"
          class="mt-6 flex gap-6 border-b border-rule text-[13.5px]"
        >
          <button
            v-for="item in RESUME_TABS"
            :id="`resume-tab-${item.key}`"
            :key="item.key"
            type="button"
            role="tab"
            class="-mb-px min-h-[44px] border-b-2 pb-3 transition-colors"
            :class="
              tab === item.key
                ? 'border-accent text-ink'
                : 'border-transparent text-ink-soft hover:text-ink'
            "
            :aria-selected="tab === item.key"
            :aria-controls="`resume-panel-${item.key}`"
            :tabindex="tab === item.key ? 0 : -1"
            :disabled="busyUploading"
            @click="selectTab(item.key)"
            @keydown="onTabKeydown($event, item.key)"
          >
            {{ item.label }}
          </button>
        </div>

        <div
          v-show="tab === 'file'"
          id="resume-panel-file"
          role="tabpanel"
          aria-labelledby="resume-tab-file"
          class="mt-6"
        >
          <UploadDropzone :busy="busyUploading" @file="onFile" />
        </div>
        <div
          v-show="tab === 'paste'"
          id="resume-panel-paste"
          role="tabpanel"
          aria-labelledby="resume-tab-paste"
          class="mt-6"
        >
          <label for="resume-text" class="label">简历文本</label>
          <textarea
            id="resume-text"
            v-model="pasteText"
            rows="10"
            class="input-box mt-2"
            aria-describedby="resume-paste-hint"
            :disabled="busyUploading"
            placeholder="把简历全文粘贴到这里，保留原有的分段和项目符号。"
          ></textarea>
          <div class="mt-4 flex flex-wrap items-center gap-x-5 gap-y-3">
            <button
              type="button"
              class="btn-primary"
              :disabled="busyUploading || !pasteText.trim()"
              :aria-busy="pasting"
              @click="submitPaste"
            >
              {{ pasting ? "正在解析…" : "解析简历" }}
            </button>
            <span
              id="resume-paste-hint"
              class="text-[12.5px] leading-5 text-ink-faint"
            >
              解析使用你配置的模型，通常需要十几秒。
            </span>
          </div>
        </div>

        <ErrorNote
          v-if="uploadError"
          class="mt-6"
          :message="uploadError.text"
          :code="uploadError.code"
        >
          <button
            v-if="canPasteFallback"
            type="button"
            class="note-action"
            @click="usePasteTab"
          >
            改用「粘贴文本」
          </button>
        </ErrorNote>

        <p v-if="busyUploading" class="notice mt-6" role="status">
          正在解析简历，模型调用可能需要十几秒，请不要关闭页面。
        </p>

        <section
          v-if="current?.resume?.json"
          class="mt-10 border-t border-rule pt-8"
        >
          <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
            <h2 class="font-display text-xl leading-snug text-ink">简历结构预览</h2>
            <span class="text-[12.5px] text-ink-faint">
              只读 · 基本信息 / 经历 / 项目 / 教育 / 技能
            </span>
          </div>
          <p class="mt-2 text-[12.5px] leading-5 text-ink-faint">
            原始文件：{{ current.resume.original_filename || "粘贴文本" }}
            · 解析状态：{{ parseStatusLabel(current.resume.parse_status) }}
          </p>
          <ResumePreview class="mt-4" :resume="current.resume.json" />
        </section>

        <div
          v-if="status === 'resume_ready' && current?.resume"
          class="mt-10 border-t border-rule pt-8"
        >
          <h2 class="font-display text-xl leading-snug text-ink">
            第二步 · 粘贴岗位 JD
          </h2>
          <p class="mt-2 max-w-2xl text-pretty text-[13.5px] leading-7 text-ink-soft">
            先拆出岗位要求，再让你核对修正，避免只按关键词改简历。
          </p>

          <label for="jd-text" class="label mt-5 block">JD 原文</label>
          <textarea
            id="jd-text"
            v-model="jdText"
            rows="9"
            class="input-box mt-2"
            :disabled="analyzingJd"
            placeholder="把岗位描述的原文粘贴到这里，包含职责、要求、加分项等。"
          ></textarea>
          <div class="mt-4 flex flex-wrap items-center gap-x-5 gap-y-3">
            <button
              type="button"
              class="btn-primary"
              :disabled="analyzingJd || !jdText.trim()"
              :aria-busy="analyzingJd"
              @click="submitJd"
            >
              {{ analyzingJd ? "正在解析 JD…" : "解析岗位 JD" }}
            </button>
            <span class="text-[12.5px] leading-5 text-ink-faint">
              解析后会进入岗位要求核对。
            </span>
          </div>

          <p v-if="analyzingJd" class="notice mt-4" role="status">
            正在调用模型拆解岗位要求，通常需要十几秒。
          </p>
          <ErrorNote
            v-if="jdRawError"
            class="mt-4"
            :message="jdRawError.text"
            :code="jdRawError.code"
          />
        </div>
      </div>

      <!-- ② 核对 JD -->
      <div v-else-if="isJdReady" class="mt-8">
        <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h2 class="font-display text-xl leading-snug text-ink">
            第二步 · 核对岗位要求
          </h2>
          <span class="text-[12.5px] text-ink-faint">模型拆分可能有偏差，请按原文修正。</span>
        </div>
        <p class="mt-2 max-w-2xl text-pretty text-[13.5px] leading-7 text-ink-soft">
          必备与加分可以互相切换，条目可以增删改。保存后进入补充公司了解这一步。
        </p>

        <JdEditor
          v-if="current?.jd?.json"
          class="mt-6"
          :jd="current.jd.json"
          :busy="savingJd"
          @save="saveJd"
        />
        <ErrorNote
          v-else
          class="mt-6"
          message="没有读取到这个会话的岗位分析结果，请刷新页面后重试。"
        />

        <ErrorNote
          v-if="jdSaveError"
          class="mt-5"
          :message="jdSaveError.text"
          :code="jdSaveError.code"
        />

        <p v-if="jdSavedNotice && showContext" class="notice mt-5" role="status">
          岗位要求已保存。补充下面的信息后，就可以开始分析。
        </p>

        <section v-if="showContext" class="mt-12 border-t border-rule pt-8">
          <h2 class="font-display text-xl leading-snug text-ink">
            第三步 · 补充你对公司 / 团队的了解
            <span class="text-[15px] text-ink-faint">（选填）</span>
          </h2>
          <div class="mt-4">
            <ContextForm :text="contextSeed" :busy="analyzing" @save="runAnalysis" />
          </div>
          <ErrorNote
            v-if="analysisError"
            class="mt-5"
            :message="analysisError.text"
            :code="analysisError.code"
          />
          <p v-if="analyzing" class="notice mt-5" role="status">
            正在分析：解析岗位要求 → 匹配简历 → 生成缺口。模型调用可能需要几十秒，请不要关闭页面。
          </p>
        </section>
      </div>

      <!-- ③ 补充了解 → 分析 -->
      <div v-else-if="isContextReady" class="mt-8">
        <h2 class="font-display text-xl leading-snug text-ink">
          第三步 · 补充你对公司 / 团队的了解
          <span class="text-[15px] text-ink-faint">（选填）</span>
        </h2>
        <div class="mt-4">
          <ContextForm :text="contextSeed" :busy="analyzing" @save="runAnalysis" />
        </div>
        <ErrorNote
          v-if="analysisError"
          class="mt-5"
          :message="analysisError.text"
          :code="analysisError.code"
        />
        <p v-if="analyzing" class="notice mt-5" role="status">
          正在分析：解析岗位要求 → 匹配简历 → 生成缺口。模型调用可能需要几十秒，请不要关闭页面。
        </p>
      </div>

      <div v-else class="mt-10 border-y border-rule px-6 py-12 text-center">
        <p class="text-[12.5px] text-ink-faint">{{ laterTitle }}</p>
        <h2 class="mt-3 font-display text-xl leading-snug text-ink">
          这一步已经完成
        </h2>
        <p
          class="mx-auto mt-3 max-w-md text-pretty text-[13.5px] leading-7 text-ink-soft"
        >
          打开报告查看匹配与缺口，继续补充，或直接查看终稿。
        </p>
        <div class="mt-7 flex flex-wrap items-center justify-center gap-x-5 gap-y-3">
          <RouterLink :to="reportPath" class="btn-primary">打开分析报告</RouterLink>
          <RouterLink :to="finalPath" class="btn-quiet">查看终稿</RouterLink>
          <RouterLink
            v-if="status === 'prepped'"
            :to="interviewPath"
            class="btn-quiet"
          >
            面试准备
          </RouterLink>
        </div>
      </div>
    </template>
  </section>
</template>
