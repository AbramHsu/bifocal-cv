<script setup lang="ts">
import { computed, ref } from "vue";

import type { FactCheckClaim, FactCheckStatus } from "../api/types";

const props = withDefaults(
  defineProps<{ claims: FactCheckClaim[]; busy?: boolean }>(),
  { busy: false },
);

const emit = defineEmits<{
  // Both unsupported-claim actions stay on one event so the parent owns every
  // resume edit; the optional action tells it which control was pressed.
  edit: [claim: FactCheckClaim, action?: "modify" | "delete"];
  acknowledge: [];
}>();

const GROUPS: {
  status: FactCheckStatus;
  label: string;
  hint: string;
}[] = [
  {
    status: "supported",
    label: "支持",
    hint: "在原简历或已确认的补充里能找到出处",
  },
  {
    status: "derived",
    label: "推断",
    hint: "由已有事实组合、概括而来，没有新增事实",
  },
  {
    status: "unsupported",
    label: "无依据",
    hint: "找不到出处；需要修改、删除，或确认知情",
  },
];

const groups = computed(() =>
  GROUPS.map((group) => ({
    ...group,
    items: props.claims.filter((claim) => claim.status === group.status),
  })),
);

const unsupportedCount = computed(
  () => props.claims.filter((claim) => claim.status === "unsupported").length,
);

// The checkbox is a local intent switch: the parent performs the actual
// acknowledge call and refetches the session.
const acknowledged = ref(false);

function onAcknowledge(event: Event): void {
  const checked =
    event.target instanceof HTMLInputElement ? event.target.checked : false;
  acknowledged.value = checked;
  if (checked) {
    emit("acknowledge");
  }
}
</script>

<template>
  <div>
    <p
      v-if="!claims.length"
      class="border-y border-rule px-5 py-8 text-[13px] text-ink-faint"
    >
      这次事实核对没有抽取到需要列出的表述。
    </p>

    <div v-else class="space-y-8">
      <section v-for="group in groups" :key="group.status">
        <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 border-b border-rule pb-2">
          <h3 class="flex items-center gap-2 text-[13.5px] font-medium text-ink">
            <span
              class="h-1.5 w-1.5 rounded-full"
              :class="
                group.status === 'supported'
                  ? 'bg-accent'
                  : group.status === 'derived'
                    ? 'bg-ink-soft'
                    : 'bg-danger'
              "
              aria-hidden="true"
            ></span>
            {{ group.label }}
            <span class="tabular-nums text-ink-faint">（{{ group.items.length }}）</span>
          </h3>
          <span class="text-[12px] text-ink-faint">{{ group.hint }}</span>
        </div>

        <p
          v-if="!group.items.length"
          class="px-1 py-4 text-[12.5px] text-ink-faint"
        >
          没有这一类内容。
        </p>

        <ul v-else class="divide-y divide-rule">
          <li
            v-for="(claim, index) in group.items"
            :key="`${group.status}-${index}`"
            class="px-1 py-4"
          >
            <p class="text-pretty text-[13.5px] leading-6 text-ink">
              {{ claim.claim }}
            </p>
            <p v-if="claim.section" class="mt-1 text-[11.5px] text-ink-faint">
              位置：{{ claim.section }}
            </p>
            <p
              v-if="claim.evidence"
              class="mt-1 text-[12px] leading-5 text-ink-soft"
            >
              <span class="text-ink-faint">出处：</span>{{ claim.evidence }}
            </p>
            <p
              v-if="claim.note"
              class="mt-1 text-[12px] leading-5 text-ink-soft"
            >
              <span class="text-ink-faint">说明：</span>{{ claim.note }}
            </p>

            <div
              v-if="group.status === 'unsupported'"
              class="mt-3 flex flex-wrap items-center gap-x-5 gap-y-2"
            >
              <button
                type="button"
                class="btn-quiet"
                :aria-label="`修改：${claim.claim}`"
                :disabled="busy"
                @click="emit('edit', claim, 'modify')"
              >
                修改
              </button>
              <button
                type="button"
                class="btn-danger"
                :aria-label="`删除：${claim.claim}`"
                :disabled="busy"
                @click="emit('edit', claim, 'delete')"
              >
                删除
              </button>
            </div>
          </li>
        </ul>
      </section>
    </div>

    <div
      v-if="unsupportedCount > 0"
      class="mt-8 border border-danger bg-danger-soft px-4 py-4"
    >
      <p class="text-[13px] leading-6 text-danger">
        还有 {{ unsupportedCount }} 条内容没有出处。可以逐条修改或删除；也可以确认知情后按当前文本导出。
      </p>
      <label class="mt-3 flex items-start gap-2 text-[13px] leading-6 text-ink-soft">
        <input
          :checked="acknowledged"
          type="checkbox"
          class="mt-1.5 accent-accent disabled:cursor-not-allowed disabled:opacity-60"
          aria-describedby="claim-ack-explanation"
          :disabled="busy"
          @change="onAcknowledge"
        />
        <span id="claim-ack-explanation">我知道这些内容没有出处</span>
      </label>
    </div>
  </div>
</template>
