<script setup lang="ts">
withDefaults(
  defineProps<{
    message: string;
    /** Backend error code, shown small for troubleshooting. */
    code?: string;
    /** When set, renders a retry action that emits `retry`. */
    retryLabel?: string;
  }>(),
  { code: "", retryLabel: "" },
);

defineEmits<{ retry: [] }>();
</script>

<template>
  <div class="error-note" role="alert">
    <p class="text-pretty">{{ message }}</p>
    <p v-if="code" class="mt-1 text-[11.5px] leading-5 opacity-80">
      错误码 <code class="font-mono">{{ code }}</code>
    </p>
    <div
      v-if="retryLabel || $slots.default"
      class="mt-2 flex flex-wrap items-center gap-x-5 gap-y-1"
    >
      <button
        v-if="retryLabel"
        type="button"
        class="note-action"
        @click="$emit('retry')"
      >
        {{ retryLabel }}
      </button>
      <slot />
    </div>
  </div>
</template>
