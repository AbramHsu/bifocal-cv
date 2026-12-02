<script setup lang="ts">
import { computed } from "vue";
import { RouterLink } from "vue-router";

const props = defineProps<{ id: string }>();

const reportPath = computed(
  () => `/sessions/${encodeURIComponent(props.id)}/report`,
);
const sessionPath = computed(
  () => `/sessions/${encodeURIComponent(props.id)}`,
);
</script>

<template>
  <section>
    <header class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <p class="text-[12.5px] tabular-nums text-ink-faint">会话 {{ id }}</p>
        <h1 class="page-title mt-2">终稿</h1>
      </div>
      <RouterLink :to="sessionPath" class="btn-quiet">返回分析步骤</RouterLink>
    </header>

    <div class="mt-10 border-y border-rule px-6 py-12 text-center">
      <p class="text-[12.5px] text-ink-faint">终稿</p>
      <h2 class="mt-3 font-display text-xl leading-snug text-ink">
        终稿预览正在接入
      </h2>
      <p class="mx-auto mt-3 max-w-md text-pretty text-[13.5px] leading-7 text-ink-soft">
        改写后的简历、事实核对结果与导出按钮会显示在这里。现在可以先回到报告查看补充内容。
      </p>
      <RouterLink :to="reportPath" class="btn-quiet mt-7 inline-block">
        返回报告与补充
      </RouterLink>
    </div>
  </section>
</template>
