<script setup lang="ts">
import { ref } from "vue";

const props = withDefaults(defineProps<{ busy?: boolean }>(), { busy: false });
const emit = defineEmits<{ file: [file: File] }>();

const ACCEPTED = [".pdf", ".docx", ".txt"];
const ACCEPT_ATTR = ".pdf,.docx,.txt";
const MAX_BYTES = 10 * 1024 * 1024;

const dragging = ref(false);
const error = ref("");
const selectedName = ref("");
const fileInput = ref<HTMLInputElement | null>(null);

function validate(file: File): string {
  const name = file.name.toLowerCase();
  if (!ACCEPTED.some((suffix) => name.endsWith(suffix))) {
    return "仅支持 PDF、DOCX、TXT 格式的文件。";
  }
  if (file.size > MAX_BYTES) {
    return "文件超过 10 MB，请压缩后再上传。";
  }
  if (file.size === 0) {
    return "文件是空的，请重新选择。";
  }
  return "";
}

function accept(file: File): void {
  if (props.busy) return;
  const problem = validate(file);
  if (problem) {
    error.value = problem;
    selectedName.value = "";
    return;
  }
  error.value = "";
  selectedName.value = file.name;
  emit("file", file);
}

function onChange(event: Event): void {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  // Reset so choosing the same file again still fires a change event.
  input.value = "";
  if (file) accept(file);
}

function onDragOver(): void {
  if (!props.busy) dragging.value = true;
}

function onDragLeave(): void {
  dragging.value = false;
}

function onDrop(event: DragEvent): void {
  dragging.value = false;
  if (props.busy) return;
  const file = event.dataTransfer?.files?.[0];
  if (file) accept(file);
}

function choose(): void {
  if (!props.busy) fileInput.value?.click();
}
</script>

<template>
  <div :aria-busy="busy">
    <div
      class="border border-dashed px-6 py-10 text-center transition-colors"
      :class="
        dragging
          ? 'border-accent bg-accent-soft'
          : 'border-rule-strong bg-paper-deep'
      "
      @dragover.prevent="onDragOver"
      @dragleave="onDragLeave"
      @drop.prevent="onDrop"
    >
      <input
        ref="fileInput"
        type="file"
        class="sr-only"
        :accept="ACCEPT_ATTR"
        :disabled="busy"
        @change="onChange"
      />
      <svg
        class="mx-auto h-7 w-7 text-ink-faint"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.6"
        aria-hidden="true"
      >
        <path
          d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Z"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
        <path
          d="M14 3v5h5M12 18v-6m-2.5 2.5L12 12l2.5 2.5"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </svg>
      <p class="mt-3 font-display text-[17px] leading-snug text-ink">
        把简历拖到这里
      </p>
      <p id="upload-formats" class="mt-2 text-[12.5px] leading-5 text-ink-faint">
        支持 PDF / DOCX / TXT，单个文件不超过 10 MB
      </p>
      <button
        type="button"
        class="btn-quiet mt-4"
        aria-describedby="upload-formats"
        :disabled="busy"
        @click="choose"
      >
        {{ busy ? "正在解析简历…" : "选择文件" }}
      </button>
      <p
        v-if="selectedName && !busy"
        class="mt-4 text-[12.5px] leading-5 text-ink-soft"
        role="status"
      >
        已选择：{{ selectedName }}
      </p>
    </div>
    <p v-if="error" class="error-note mt-4" role="alert">{{ error }}</p>
  </div>
</template>
