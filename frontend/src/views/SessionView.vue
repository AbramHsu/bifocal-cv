<script setup lang="ts">
import { RouterLink } from "vue-router";

defineProps<{ id: string }>();
</script>

<template>
  <section>
    <p class="text-[12.5px] tabular-nums text-ink-faint">会话 {{ id }}</p>
    <h1 class="page-title mt-2">分析详情</h1>
    <p class="mt-3 max-w-xl text-[13.5px] leading-7 text-ink-soft">
      上传简历、编辑岗位与查看报告的界面将在下一步接入。当前可以先在分析记录与模型设置之间切换。
    </p>
    <RouterLink to="/" class="btn-quiet mt-8 inline-block">返回分析记录</RouterLink>
  </section>
</template>
