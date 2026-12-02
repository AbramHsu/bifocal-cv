<script setup lang="ts">
import { nextTick, ref, watch } from "vue";
import { RouterLink, RouterView, useRoute } from "vue-router";

const route = useRoute();
const main = ref<HTMLElement | null>(null);

// Move keyboard and screen-reader focus to the new page after navigation.
// preventScroll keeps the router's scroll restoration in charge.
watch(
  () => route.fullPath,
  async () => {
    await nextTick();
    main.value?.focus({ preventScroll: true });
  },
);
</script>

<template>
  <div class="flex min-h-dvh flex-col">
    <a class="skip-link" href="#main">跳到主要内容</a>

    <header
      class="sticky top-0 z-30 border-b border-rule bg-paper/90 backdrop-blur-sm"
    >
      <div
        class="mx-auto flex w-full max-w-reading items-center justify-between gap-4 px-5 py-4 sm:gap-6 sm:px-8 sm:py-5"
      >
        <RouterLink to="/" class="group flex items-center gap-2.5 sm:gap-3">
          <svg
            class="h-[22px] w-[22px] shrink-0"
            viewBox="0 0 32 32"
            fill="none"
            aria-hidden="true"
          >
            <circle
              cx="13"
              cy="16"
              r="7.5"
              stroke="currentColor"
              stroke-width="2.2"
            />
            <circle
              cx="19"
              cy="16"
              r="7.5"
              stroke="#0F766E"
              stroke-width="2.2"
            />
          </svg>
          <span
            class="font-display text-[1.4rem] leading-none tracking-tight text-ink sm:text-[1.55rem]"
          >
            bifocal<span class="text-accent">.cv</span>
          </span>
          <span class="hidden text-[12.5px] text-ink-faint md:inline">
            简历与岗位的距离，看清再改
          </span>
        </RouterLink>
        <nav aria-label="主导航" class="flex items-center gap-4 text-[13.5px] sm:gap-6">
          <RouterLink to="/" class="nav-link">分析记录</RouterLink>
          <RouterLink to="/settings" class="nav-link">模型设置</RouterLink>
        </nav>
      </div>
    </header>

    <main
      id="main"
      ref="main"
      tabindex="-1"
      class="mx-auto w-full max-w-reading flex-1 px-5 py-10 focus:outline-none sm:px-8 sm:py-14"
    >
      <RouterView />
    </main>

    <footer class="border-t border-rule">
      <div
        class="mx-auto flex w-full max-w-reading flex-wrap items-center justify-between gap-x-6 gap-y-1 px-5 py-6 text-[12px] text-ink-faint sm:px-8"
      >
        <span>本机运行，简历数据只保存在这台机器上。</span>
        <span>无账户 · 无遥测</span>
      </div>
    </footer>
  </div>
</template>
