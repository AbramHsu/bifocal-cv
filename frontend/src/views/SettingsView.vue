<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";

import { messageOf } from "../api/client";
import type { SettingsPayload, TestConnectionResult } from "../api/types";
import ErrorNote from "../components/ErrorNote.vue";
import LoadingState from "../components/LoadingState.vue";
import { useSessionStore } from "../stores/session";

interface Preset {
  id: string;
  label: string;
  base_url?: string;
  model?: string;
}

const PRESETS: Preset[] = [
  {
    id: "deepseek",
    label: "DeepSeek",
    base_url: "https://api.deepseek.com",
    model: "deepseek-chat",
  },
  {
    id: "openai",
    label: "OpenAI",
    base_url: "https://api.openai.com/v1",
    model: "gpt-4o-mini",
  },
  {
    id: "ollama",
    label: "Ollama",
    base_url: "http://127.0.0.1:11434/v1",
    model: "qwen2.5:7b",
  },
  { id: "custom", label: "自定义" },
];

const store = useSessionStore();

const form = reactive<SettingsPayload>({
  base_url: "",
  api_key: "",
  model: "",
  temperature: 0.2,
});

const initializing = ref(true);
const saving = ref(false);
const testing = ref(false);
const error = ref("");
const notice = ref("");
const testResult = ref<TestConnectionResult | null>(null);
const activePreset = ref("custom");
const showKey = ref(false);
const keyTouched = ref(false);

const keyPlaceholder = computed(() => store.settings?.api_key_masked || "sk-…");
const keyIsSet = computed(() => Boolean(store.settings?.api_key_set));
// Only warn about clearing a saved key after the user has actually engaged
// with the field, so a fresh page load does not look like a pending deletion.
const willClearKey = computed(
  () => keyTouched.value && keyIsSet.value && form.api_key.trim() === "",
);

onMounted(load);

async function load(): Promise<void> {
  try {
    const loaded = await store.fetchSettings();
    form.base_url = loaded.base_url;
    form.model = loaded.model;
    form.temperature = loaded.temperature;
    activePreset.value = presetFor(loaded.base_url, loaded.model);
  } catch (err) {
    error.value = messageOf(err);
  } finally {
    initializing.value = false;
  }
}

function presetFor(baseUrl: string, model: string): string {
  const match = PRESETS.find(
    (preset) => preset.base_url === baseUrl && preset.model === model,
  );
  return match ? match.id : "custom";
}

function applyPreset(preset: Preset): void {
  activePreset.value = preset.id;
  resetFeedback();
  if (preset.base_url) form.base_url = preset.base_url;
  if (preset.model) form.model = preset.model;
}

function markCustom(): void {
  activePreset.value = "custom";
  resetFeedback();
}

function resetFeedback(): void {
  error.value = "";
  notice.value = "";
  testResult.value = null;
}

function clampTemperature(value: number): number {
  if (!Number.isFinite(value)) return 0.2;
  return Math.min(2, Math.max(0, value));
}

async function save(): Promise<void> {
  error.value = "";
  notice.value = "";
  testResult.value = null;
  if (!form.base_url.trim() || !form.model.trim()) {
    error.value = "请填写接口地址与模型名称。";
    return;
  }

  const temperature = clampTemperature(Number(form.temperature));
  form.temperature = temperature;
  saving.value = true;
  try {
    const saved = await store.saveSettings({
      base_url: form.base_url.trim(),
      api_key: form.api_key.trim(),
      model: form.model.trim(),
      temperature,
    });
    form.api_key = "";
    showKey.value = false;
    keyTouched.value = false;
    notice.value = saved.api_key_set
      ? "已保存。"
      : "已保存；当前没有可用的 API Key。";
  } catch (err) {
    error.value = messageOf(err);
  } finally {
    saving.value = false;
  }
}

async function testConnection(): Promise<void> {
  error.value = "";
  notice.value = "";
  testResult.value = null;
  testing.value = true;
  try {
    testResult.value = await store.testConnection();
  } catch (err) {
    error.value = messageOf(err);
  } finally {
    testing.value = false;
  }
}
</script>

<template>
  <section>
    <header>
      <p class="eyebrow">OpenAI 兼容接口</p>
      <h1 class="page-title mt-2">模型设置</h1>
      <p class="mt-3 max-w-xl text-[13.5px] leading-7 text-ink-soft">
        bifocal 通过 OpenAI 兼容接口调用你选择的模型。填好后先保存，再测试连接。
      </p>
    </header>

    <LoadingState v-if="initializing" label="正在读取设置…" :lines="5" />

    <template v-else>
      <ErrorNote v-if="error" class="mt-8" :message="error" />

      <form class="mt-10" @submit.prevent="save">
        <div class="grid gap-x-10 gap-y-8 md:grid-cols-[8.5rem_minmax(0,1fr)]">
          <p class="label md:pt-3" id="preset-label">预设</p>
          <div
            class="flex flex-wrap items-baseline gap-x-6 gap-y-2"
            role="group"
            aria-labelledby="preset-label"
          >
            <button
              v-for="preset in PRESETS"
              :key="preset.id"
              type="button"
              class="-mb-px min-h-[32px] border-b-2 pb-1 text-[13.5px] transition-colors"
              :class="
                activePreset === preset.id
                  ? 'border-accent text-accent'
                  : 'border-transparent text-ink-soft hover:text-ink'
              "
              :aria-pressed="activePreset === preset.id"
              @click="applyPreset(preset)"
            >
              {{ preset.label }}
            </button>
          </div>

          <label for="base_url" class="label md:pt-3">接口地址</label>
          <div>
            <input
              id="base_url"
              v-model="form.base_url"
              type="url"
              inputmode="url"
              class="field"
              placeholder="https://api.deepseek.com"
              autocomplete="off"
              spellcheck="false"
              @input="markCustom"
            />
            <p class="hint">OpenAI 兼容接口，通常以 /v1 结尾。</p>
          </div>

          <label for="api_key" class="label md:pt-3">API Key</label>
          <div>
            <div class="relative">
              <input
                id="api_key"
                v-model="form.api_key"
                :type="showKey ? 'text' : 'password'"
                class="field pr-12"
                :placeholder="keyPlaceholder"
                autocomplete="new-password"
                spellcheck="false"
                :aria-describedby="willClearKey ? 'key-warning' : 'key-hint'"
                @focus="keyTouched = true"
                @input="resetFeedback"
              />
              <button
                type="button"
                class="absolute inset-y-0 right-0 inline-flex min-w-[44px] items-center justify-center text-ink-faint transition-colors hover:text-ink"
                :aria-label="showKey ? '隐藏 API Key' : '显示 API Key'"
                :aria-pressed="showKey"
                @click="showKey = !showKey"
              >
                <svg
                  v-if="!showKey"
                  class="h-4 w-4"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                  aria-hidden="true"
                >
                  <path
                    d="M2.5 12s3.5-6.5 9.5-6.5 9.5 6.5 9.5 6.5-3.5 6.5-9.5 6.5S2.5 12 2.5 12Z"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  />
                  <circle cx="12" cy="12" r="2.8" />
                </svg>
                <svg
                  v-else
                  class="h-4 w-4"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                  aria-hidden="true"
                >
                  <path
                    d="m3 3 18 18M10.6 6.1A10.8 10.8 0 0 1 12 6c6 0 9.5 6 9.5 6a17 17 0 0 1-3.2 3.8M6.1 6.7A16.5 16.5 0 0 0 2.5 12S6 18 12 18a10 10 0 0 0 3.3-.55"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  />
                </svg>
              </button>
            </div>
            <p v-if="willClearKey" id="key-warning" class="hint text-danger">
              当前已保存一个 API Key；留空保存会将它清除。
            </p>
            <p v-else id="key-hint" class="hint">
              {{
                keyIsSet
                  ? "已保存的 key 不会回填；输入新 key 可替换，留空保存会清除它。"
                  : "仅保存在本机 SQLite，以明文存储。"
              }}
            </p>
          </div>

          <label for="model" class="label md:pt-3">模型</label>
          <div>
            <input
              id="model"
              v-model="form.model"
              type="text"
              class="field"
              placeholder="deepseek-chat"
              autocomplete="off"
              spellcheck="false"
              @input="markCustom"
            />
            <p class="hint">填写接口方提供的模型名称。</p>
          </div>

          <label for="temperature" class="label md:pt-3">温度</label>
          <div>
            <input
              id="temperature"
              v-model.number="form.temperature"
              type="number"
              inputmode="decimal"
              min="0"
              max="2"
              step="0.1"
              class="field max-w-[8rem] tabular-nums"
              @input="resetFeedback"
            />
            <p class="hint">事实类任务建议 0.1 到 0.3；越高越发散。</p>
          </div>
        </div>

        <div
          class="mt-10 space-y-2 border-l-2 border-accent bg-accent-soft px-4 py-3 text-[12.5px] leading-6 text-ink-soft"
          role="note"
        >
          <p>
            API Key 只保存在本机 SQLite 数据库（明文），除你配置的模型接口外，不会发送到任何地方。
          </p>
          <p>
            使用本工具时，简历、岗位 JD、补充内容与报告等文本会发送到你上面配置的模型接口（第三方服务）用于分析与改写。请只填写你信任的接口地址与 Key。
          </p>
        </div>

        <div class="mt-8 flex flex-wrap items-center gap-x-6 gap-y-3 border-t border-rule pt-6">
          <button
            type="submit"
            class="btn-primary"
            :disabled="saving"
            :aria-busy="saving"
          >
            {{ saving ? "正在保存…" : "保存设置" }}
          </button>
          <button
            type="button"
            class="btn-quiet"
            :disabled="testing || saving"
            :aria-busy="testing"
            @click="testConnection"
          >
            {{ testing ? "正在测试…" : "测试连接" }}
          </button>
          <span v-if="notice" class="text-[13px] text-accent" role="status">
            {{ notice }}
          </span>
        </div>

        <p v-if="testResult" class="notice mt-4" role="status">
          连接正常：{{ testResult.model }}，{{ testResult.latency_ms }} ms
        </p>
        <p class="mt-3 text-[12.5px] leading-5 text-ink-faint">
          测试连接使用已保存的设置；如果刚改过表单，请先保存。
        </p>
      </form>
    </template>
  </section>
</template>
