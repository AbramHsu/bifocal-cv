<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { RouterLink, useRouter } from "vue-router";

import { ApiError, messageOf } from "../api/client";
import type { JdAnalysis, SessionDetail, SessionStatus } from "../api/types";
import ContextForm from "../components/ContextForm.vue";
import JdEditor from "../components/JdEditor.vue";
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

function usePasteTab(): void {
  tab.value = "paste";
}
</script>

<template>
  <section>
    <header class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <p class="text-[12.5px] tabular-nums text-ink-faint">会话 {{ id }}</p>
        <h1 class="page-title mt-2">{{ current ? title : "分析详情" }}</h1>
      </div>
      <RouterLink to="/" class="btn-quiet">返回分析记录</RouterLink>
    </header>

    <p
      v-if="loadingDetail"
      class="mt-10 text-[13.5px] text-ink-faint"
      role="status"
    >
      正在读取这次分析…
    </p>

    <div v-else-if="loadError" class="mt-8">
      <p class="error-note" role="alert">
        <span class="block">{{ loadError.text }}</span>
        <span v-if="loadError.code" class="mt-1 block text-[11.5px] opacity-80">
          错误码：{{ loadError.code }}
        </span>
      </p>
      <p class="mt-5">
        <RouterLink to="/" class="btn-quiet">返回分析记录</RouterLink>
      </p>
    </div>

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

        <div class="mt-6 flex gap-6 border-b border-rule text-[13.5px]">
          <button
            type="button"
            class="-mb-px border-b-2 pb-3 transition-colors"
            :class="
              tab === 'file'
                ? 'border-accent text-ink'
                : 'border-transparent text-ink-soft hover:text-ink'
            "
            :disabled="uploading || pasting"
            @click="tab = 'file'"
          >
            上传文件
          </button>
          <button
            type="button"
            class="-mb-px border-b-2 pb-3 transition-colors"
            :class="
              tab === 'paste'
                ? 'border-accent text-ink'
                : 'border-transparent text-ink-soft hover:text-ink'
            "
            :disabled="uploading || pasting"
            @click="tab = 'paste'"
          >
            粘贴文本
          </button>
        </div>

        <div v-if="tab === 'file'" class="mt-6">
          <UploadDropzone :busy="uploading" @file="onFile" />
        </div>
        <div v-else class="mt-6">
          <label for="resume-text" class="label">简历文本</label>
          <textarea
            id="resume-text"
            v-model="pasteText"
            rows="10"
            class="mt-2 w-full border border-rule bg-surface px-4 py-3 text-[13.5px] leading-6 text-ink placeholder:text-ink-faint focus:border-accent focus:outline-none"
            :disabled="uploading || pasting"
            placeholder="把简历全文粘贴到这里，保留原有的分段和项目符号。"
          ></textarea>
          <div class="mt-4 flex flex-wrap items-center gap-x-5 gap-y-3">
            <button
              type="button"
              class="btn-primary"
              :disabled="uploading || pasting || !pasteText.trim()"
              @click="submitPaste"
            >
              {{ pasting ? "正在解析…" : "解析简历" }}
            </button>
            <span class="text-[12.5px] leading-5 text-ink-faint">
              解析使用你配置的模型，通常需要十几秒。
            </span>
          </div>
        </div>

        <p v-if="uploadError" class="error-note mt-6" role="alert">
          <span class="block">{{ uploadError.text }}</span>
          <span v-if="uploadError.code" class="mt-1 block text-[11.5px] opacity-80">
            错误码：{{ uploadError.code }}
          </span>
          <button
            v-if="canPasteFallback"
            type="button"
            class="mt-2 underline underline-offset-4"
            @click="usePasteTab"
          >
            改用「粘贴文本」
          </button>
        </p>

        <p v-if="uploading || pasting" class="notice mt-6" role="status">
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
            class="mt-2 w-full border border-rule bg-surface px-4 py-3 text-[13.5px] leading-6 text-ink placeholder:text-ink-faint focus:border-accent focus:outline-none"
            :disabled="analyzingJd"
            placeholder="把岗位描述的原文粘贴到这里，包含职责、要求、加分项等。"
          ></textarea>
          <div class="mt-4 flex flex-wrap items-center gap-x-5 gap-y-3">
            <button
              type="button"
              class="btn-primary"
              :disabled="analyzingJd || !jdText.trim()"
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
          <p v-if="jdRawError" class="error-note mt-4" role="alert">
            <span class="block">{{ jdRawError.text }}</span>
            <span v-if="jdRawError.code" class="mt-1 block text-[11.5px] opacity-80">
              错误码：{{ jdRawError.code }}
            </span>
          </p>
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
        <p v-else class="error-note mt-6" role="alert">
          没有读取到这个会话的岗位分析结果，请刷新页面后重试。
        </p>

        <p v-if="jdSaveError" class="error-note mt-5" role="alert">
          <span class="block">{{ jdSaveError.text }}</span>
          <span v-if="jdSaveError.code" class="mt-1 block text-[11.5px] opacity-80">
            错误码：{{ jdSaveError.code }}
          </span>
        </p>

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
          <p v-if="analysisError" class="error-note mt-5" role="alert">
            <span class="block">{{ analysisError.text }}</span>
            <span v-if="analysisError.code" class="mt-1 block text-[11.5px] opacity-80">
              错误码：{{ analysisError.code }}
            </span>
          </p>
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
        <p v-if="analysisError" class="error-note mt-5" role="alert">
          <span class="block">{{ analysisError.text }}</span>
          <span v-if="analysisError.code" class="mt-1 block text-[11.5px] opacity-80">
            错误码：{{ analysisError.code }}
          </span>
        </p>
        <p v-if="analyzing" class="notice mt-5" role="status">
          正在分析：解析岗位要求 → 匹配简历 → 生成缺口。模型调用可能需要几十秒，请不要关闭页面。
        </p>
      </div>

      <!-- ④ 之后由 Task 18 / 19 接管的页面 -->
      <div v-else class="mt-10 border-y border-rule px-6 py-12 text-center">
        <p class="text-[12.5px] text-ink-faint">{{ laterTitle }}</p>
        <h2 class="mt-3 font-display text-xl leading-snug text-ink">
          分析报告在下一步
        </h2>
        <p
          class="mx-auto mt-3 max-w-md text-pretty text-[13.5px] leading-7 text-ink-soft"
        >
          报告与后续的补充、终稿界面将在接下来的任务中接入。现在可以先打开报告路径。
        </p>
        <RouterLink :to="reportPath" class="btn-primary mt-7">
          打开分析报告
        </RouterLink>
      </div>
    </template>
  </section>
</template>
