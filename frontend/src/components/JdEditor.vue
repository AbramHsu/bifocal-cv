<script setup lang="ts">
import { ref, watch } from "vue";

import type {
  HardConstraint,
  JdAnalysis,
  RequirementItem,
} from "../api/types";

const props = withDefaults(
  defineProps<{ jd: JdAnalysis; busy?: boolean }>(),
  { busy: false },
);
const emit = defineEmits<{ save: [jd: JdAnalysis] }>();

function clone(jd: JdAnalysis): JdAnalysis {
  return JSON.parse(JSON.stringify(jd)) as JdAnalysis;
}

const draft = ref<JdAnalysis>(clone(props.jd));

watch(
  () => props.jd,
  (jd) => {
    draft.value = clone(jd);
  },
  { deep: true },
);

function addRequirement(list: RequirementItem[]): void {
  list.push({ id: "", text: "", category: "skill", basis: "explicit" });
}

function addHardConstraint(): void {
  const item: HardConstraint = {
    id: "",
    text: "",
    type: "other",
    basis: "explicit",
  };
  draft.value.hard_constraints.push(item);
}

function removeAt(list: unknown[], index: number): void {
  list.splice(index, 1);
}

function moveToNice(item: RequirementItem, index: number): void {
  draft.value.must_have.splice(index, 1);
  draft.value.nice_to_have.push({ ...item });
}

function moveToMust(item: RequirementItem, index: number): void {
  draft.value.nice_to_have.splice(index, 1);
  draft.value.must_have.push({ ...item });
}

function cleanRequirements(items: RequirementItem[]): RequirementItem[] {
  return items
    .filter((item) => item.text.trim())
    .map((item) => ({
      ...item,
      text: item.text.trim(),
      category: item.category.trim() || "skill",
    }));
}

function submit(): void {
  if (props.busy) return;
  const source = draft.value;
  const payload: JdAnalysis = {
    ...clone(source),
    title: source.title.trim(),
    company: source.company.trim(),
    must_have: cleanRequirements(source.must_have),
    nice_to_have: cleanRequirements(source.nice_to_have),
    hard_constraints: source.hard_constraints
      .filter((item) => item.text.trim())
      .map((item) => ({
        ...item,
        text: item.text.trim(),
        type: item.type.trim() || "other",
      })),
  };
  emit("save", payload);
}
</script>

<template>
  <form @submit.prevent="submit">
    <div class="grid gap-x-8 gap-y-5 sm:grid-cols-2">
      <label class="block">
        <span class="label">岗位名称</span>
        <input
          v-model="draft.title"
          type="text"
          class="field mt-1"
          placeholder="例如：高级后端工程师"
          spellcheck="false"
        />
      </label>
      <label class="block">
        <span class="label">公司</span>
        <input
          v-model="draft.company"
          type="text"
          class="field mt-1"
          placeholder="例如：某科技公司"
          spellcheck="false"
        />
      </label>
    </div>

    <p
      v-if="draft.seniority || draft.domain"
      class="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-[12.5px] text-ink-faint"
    >
      <span v-if="draft.seniority">职级：{{ draft.seniority }}</span>
      <span v-if="draft.domain">领域：{{ draft.domain }}</span>
    </p>

    <section v-if="draft.responsibilities.length" class="mt-8">
      <h3 class="label">职责</h3>
      <ul
        class="mt-3 space-y-1.5 border-l-2 border-rule pl-4 text-[13.5px] leading-6 text-ink-soft"
      >
        <li v-for="(item, index) in draft.responsibilities" :key="index">
          {{ item.text }}
        </li>
      </ul>
    </section>

    <section class="mt-8">
      <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <h3 class="label">必备要求</h3>
        <button
          type="button"
          class="btn-quiet text-[12.5px]"
          @click="addRequirement(draft.must_have)"
        >
          + 添加必备要求
        </button>
      </div>
      <p v-if="!draft.must_have.length" class="hint">还没有必备要求。</p>
      <ul v-else class="mt-2 divide-y divide-rule border-y border-rule">
        <li
          v-for="(item, index) in draft.must_have"
          :key="index"
          class="flex flex-wrap items-center gap-x-4 gap-y-2 py-3"
        >
          <input
            v-model="item.text"
            type="text"
            class="field min-w-[12rem] flex-1"
            :aria-label="`必备要求 ${index + 1}`"
            placeholder="要求原文"
            spellcheck="false"
          />
          <input
            v-model="item.category"
            type="text"
            class="field w-[7.5rem] text-[12.5px]"
            :aria-label="`必备要求 ${index + 1} 的分类`"
            placeholder="分类"
            spellcheck="false"
          />
          <span v-if="item.basis === 'inferred'" class="text-[11.5px] text-ink-faint">
            推断
          </span>
          <button
            type="button"
            class="btn-quiet text-[12.5px]"
            :aria-label="`把第 ${index + 1} 条必备要求改为加分项`"
            @click="moveToNice(item, index)"
          >
            改为加分项
          </button>
          <button
            type="button"
            class="btn-danger text-[12.5px]"
            :aria-label="`删除第 ${index + 1} 条必备要求`"
            @click="removeAt(draft.must_have, index)"
          >
            删除
          </button>
        </li>
      </ul>
    </section>

    <section class="mt-8">
      <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <h3 class="label">加分项</h3>
        <button
          type="button"
          class="btn-quiet text-[12.5px]"
          @click="addRequirement(draft.nice_to_have)"
        >
          + 添加加分项
        </button>
      </div>
      <p v-if="!draft.nice_to_have.length" class="hint">还没有加分项。</p>
      <ul v-else class="mt-2 divide-y divide-rule border-y border-rule">
        <li
          v-for="(item, index) in draft.nice_to_have"
          :key="index"
          class="flex flex-wrap items-center gap-x-4 gap-y-2 py-3"
        >
          <input
            v-model="item.text"
            type="text"
            class="field min-w-[12rem] flex-1"
            :aria-label="`加分项 ${index + 1}`"
            placeholder="要求原文"
            spellcheck="false"
          />
          <input
            v-model="item.category"
            type="text"
            class="field w-[7.5rem] text-[12.5px]"
            :aria-label="`加分项 ${index + 1} 的分类`"
            placeholder="分类"
            spellcheck="false"
          />
          <span v-if="item.basis === 'inferred'" class="text-[11.5px] text-ink-faint">
            推断
          </span>
          <button
            type="button"
            class="btn-quiet text-[12.5px]"
            :aria-label="`把第 ${index + 1} 条加分项改为必备要求`"
            @click="moveToMust(item, index)"
          >
            改为必备
          </button>
          <button
            type="button"
            class="btn-danger text-[12.5px]"
            :aria-label="`删除第 ${index + 1} 条加分项`"
            @click="removeAt(draft.nice_to_have, index)"
          >
            删除
          </button>
        </li>
      </ul>
    </section>

    <section class="mt-8">
      <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <h3 class="label">硬约束</h3>
        <button type="button" class="btn-quiet text-[12.5px]" @click="addHardConstraint">
          + 添加硬约束
        </button>
      </div>
      <p v-if="!draft.hard_constraints.length" class="hint">还没有硬约束。</p>
      <ul v-else class="mt-2 divide-y divide-rule border-y border-rule">
        <li
          v-for="(item, index) in draft.hard_constraints"
          :key="index"
          class="flex flex-wrap items-center gap-x-4 gap-y-2 py-3"
        >
          <input
            v-model="item.text"
            type="text"
            class="field min-w-[12rem] flex-1"
            :aria-label="`硬约束 ${index + 1}`"
            placeholder="约束原文"
            spellcheck="false"
          />
          <input
            v-model="item.type"
            type="text"
            class="field w-[7.5rem] text-[12.5px]"
            :aria-label="`硬约束 ${index + 1} 的类型`"
            placeholder="类型"
            spellcheck="false"
          />
          <button
            type="button"
            class="btn-danger text-[12.5px]"
            :aria-label="`删除第 ${index + 1} 条硬约束`"
            @click="removeAt(draft.hard_constraints, index)"
          >
            删除
          </button>
        </li>
      </ul>
    </section>

    <div v-if="draft.keywords.length" class="mt-8">
      <h3 class="label">关键词</h3>
      <div class="mt-3 flex flex-wrap gap-2">
        <span
          v-for="(keyword, index) in draft.keywords"
          :key="index"
          class="border border-rule px-2 py-0.5 text-[12px] leading-5 text-ink-soft"
        >
          {{ keyword }}
        </span>
      </div>
    </div>

    <div class="mt-10 flex flex-wrap items-center gap-x-5 gap-y-3 border-t border-rule pt-6">
      <button type="submit" class="btn-primary" :disabled="busy">
        {{ busy ? "正在保存…" : "保存并继续" }}
      </button>
      <span class="text-[12.5px] leading-5 text-ink-faint">
        保存后，可以继续补充公司了解，再开始分析。
      </span>
    </div>
  </form>
</template>
