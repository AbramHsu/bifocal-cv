<script setup lang="ts">
import { RouterLink, RouterView } from "vue-router";
</script>

<template>
  <div class="flex min-h-screen flex-col">
    <header class="border-b border-rule">
      <div
        class="mx-auto flex w-full max-w-reading items-end justify-between gap-6 px-5 py-6 sm:px-8"
      >
        <RouterLink to="/" class="group flex items-baseline gap-3">
          <span class="font-display text-[1.6rem] leading-none tracking-tight text-ink">
            bifocal<span class="text-accent">.cv</span>
          </span>
          <span class="hidden text-[12.5px] text-ink-faint sm:inline">
            简历与岗位的距离，看清再改
          </span>
        </RouterLink>
        <nav class="flex items-center gap-6 text-[13.5px]">
          <RouterLink to="/" class="nav-link">分析记录</RouterLink>
          <RouterLink to="/settings" class="nav-link">模型设置</RouterLink>
        </nav>
      </div>
    </header>

    <main class="mx-auto w-full max-w-reading flex-1 px-5 py-10 sm:px-8 sm:py-14">
      <RouterView />
    </main>

    <footer class="border-t border-rule">
      <div class="mx-auto w-full max-w-reading px-5 py-6 text-[12px] text-ink-faint sm:px-8">
        本机运行，简历数据只保存在这台机器上。
      </div>
    </footer>
  </div>
</template>
