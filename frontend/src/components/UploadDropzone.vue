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
  <div>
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
      <p class="font-display text-[17px] leading-snug text-ink">
        把简历拖到这里
      </p>
      <p class="mt-2 text-[12.5px] leading-5 text-ink-faint">
        支持 PDF / DOCX / TXT，单个文件不超过 10 MB
      </p>
      <button
        type="button"
        class="btn-quiet mt-4"
        :disabled="busy"
        @click="choose"
      >
        {{ busy ? "正在解析简历…" : "选择文件" }}
      </button>
      <p
        v-if="selectedName && !busy"
        class="mt-4 text-[12.5px] leading-5 text-ink-soft"
      >
        已选择：{{ selectedName }}
      </p>
    </div>
    <p v-if="error" class="error-note mt-4" role="alert">{{ error }}</p>
  </div>
</template>
