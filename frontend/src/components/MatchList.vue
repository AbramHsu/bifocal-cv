<script setup lang="ts">
import type { MatchItem } from "../api/types";

defineProps<{ matches: MatchItem[] }>();

const STRENGTH_LABELS: Record<string, string> = {
  strong: "强匹配",
  partial: "部分匹配",
};

const strengthLabel = (strength: string): string =>
  STRENGTH_LABELS[strength] ?? strength;
</script>

<template>
  <div>
    <p v-if="!matches.length" class="border-y border-rule px-5 py-8 text-[13px] text-ink-faint">
      报告里没有列出可以引用的匹配点。
    </p>

    <ol v-else class="divide-y divide-rule border-y border-rule">
      <li
        v-for="(match, index) in matches"
        :key="match.requirement_id || index"
        class="px-1 py-6 sm:px-3"
      >
        <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-2">
          <h3 class="max-w-2xl text-pretty text-[14.5px] font-medium leading-7 text-ink">
            {{ match.requirement }}
          </h3>
          <span
            class="inline-flex shrink-0 items-center gap-1.5 border px-2 py-0.5 text-[11.5px] leading-5"
            :class="
              match.strength === 'strong'
                ? 'border-accent text-accent'
                : 'border-rule-strong text-ink-soft'
            "
          >
            <span
              class="h-1.5 w-1.5 rounded-full"
              :class="match.strength === 'strong' ? 'bg-accent' : 'bg-rule-strong'"
              aria-hidden="true"
            ></span>
            {{ strengthLabel(match.strength) }}
          </span>
        </div>

        <blockquote
          v-if="match.resume_quote"
          class="mt-4 border-l-2 border-rule-strong pl-4 font-display text-[14px] leading-7 text-ink-soft"
        >
          <p class="text-pretty">{{ match.resume_quote }}</p>
          <cite
            v-if="match.resume_section"
            class="mt-1 block text-[11.5px] not-italic text-ink-faint"
          >
            简历 · {{ match.resume_section }}
          </cite>
        </blockquote>

        <p v-if="match.why" class="mt-3 text-pretty text-[13px] leading-6 text-ink-soft">
          {{ match.why }}
        </p>
      </li>
    </ol>
  </div>
</template>
