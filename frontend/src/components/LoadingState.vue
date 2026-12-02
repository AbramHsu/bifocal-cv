<script setup lang="ts">
withDefaults(
  defineProps<{
    label?: string;
    /** Number of text lines in the skeleton. */
    lines?: number;
    /** Number of card-shaped skeletons (e.g. the two score cards). */
    cards?: number;
  }>(),
  { label: "正在加载…", lines: 4, cards: 0 },
);
</script>

<template>
  <div class="mt-10" aria-busy="true">
    <p class="sr-only" role="status">{{ label }}</p>

    <div v-if="cards" class="grid gap-5 md:grid-cols-2">
      <div
        v-for="n in cards"
        :key="`card-${n}`"
        class="border border-rule bg-surface px-5 py-6 sm:px-6"
      >
        <div class="skeleton h-2.5 w-24"></div>
        <div class="skeleton mt-4 h-5 w-36"></div>
        <div class="skeleton mt-7 h-12 w-24"></div>
        <div class="skeleton mt-6 h-2.5 w-full"></div>
        <div class="skeleton mt-3 h-2.5 w-2/3"></div>
      </div>
    </div>

    <div class="space-y-3">
      <div
        v-for="n in lines"
        :key="`line-${n}`"
        class="skeleton h-3.5"
        :class="n % 3 === 0 ? 'w-2/3' : 'w-full'"
      ></div>
    </div>
  </div>
</template>
