<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";

import type { FactCheckClaim, ResumeJSON } from "../api/types";
import {
  claimTextMatches,
  locateClaimInResume,
  type ClaimTarget,
} from "../lib/claimLocation";

interface ClaimRequest {
  claim: FactCheckClaim;
  action: "modify" | "delete";
}

const props = withDefaults(
  defineProps<{
    resume: ResumeJSON;
    claims?: FactCheckClaim[];
    activeClaim?: ClaimRequest | null;
    disabled?: boolean;
  }>(),
  {
    claims: () => [],
    activeClaim: null,
    disabled: false,
  },
);

const emit = defineEmits<{
  patch: [payload: { path: (string | number)[]; value: string | null }];
}>();

const root = ref<HTMLElement | null>(null);
const editing = ref<ClaimTarget | null>(null);
const draft = ref("");
const missing = ref<FactCheckClaim | null>(null);

const unsupportedClaims = computed(() =>
  props.claims.filter((claim) => claim.status === "unsupported"),
);

function unsupportedClaimFor(text: string): FactCheckClaim | null {
  return (
    unsupportedClaims.value.find((claim) =>
      claimTextMatches(text, claim.claim),
    ) ?? null
  );
}

function scrollToEditor(): void {
  void nextTick(() => {
    const editor = root.value?.querySelector<HTMLElement>("[data-claim-editor]");
    editor?.scrollIntoView({ block: "center", behavior: "smooth" });
  });
}

function startEdit(target: ClaimTarget): void {
  if (props.disabled) return;
  missing.value = null;
  editing.value = target;
  draft.value = target.text;
  scrollToEditor();
}

function bulletTarget(
  section: "experience" | "projects",
  itemIndex: number,
  bulletIndex: number,
): ClaimTarget {
  if (section === "experience") {
    const item = props.resume.experience[itemIndex];
    return {
      path: ["resume", "experience", itemIndex, "bullets", bulletIndex],
      text: item.bullets[bulletIndex],
      kind: "bullet",
      label: item.company || item.title || "工作经历",
    };
  }
  const item = props.resume.projects[itemIndex];
  return {
    path: ["resume", "projects", itemIndex, "bullets", bulletIndex],
    text: item.bullets[bulletIndex],
    kind: "bullet",
    label: item.name || "项目",
  };
}

function isEditing(path: (string | number)[]): boolean {
  const current = editing.value;
  if (!current || current.path.length !== path.length) return false;
  return current.path.every((segment, index) => segment === path[index]);
}

function cancelEdit(): void {
  editing.value = null;
  draft.value = "";
}

function saveEdit(): void {
  const value = draft.value.trim();
  if (!editing.value || props.disabled || !value) return;
  emit("patch", { path: editing.value.path, value });
  editing.value = null;
}

function deleteTarget(): void {
  if (!editing.value || props.disabled) return;
  emit("patch", { path: editing.value.path, value: null });
  editing.value = null;
}

watch(
  () => props.activeClaim,
  (request) => {
    if (!request || props.disabled) return;
    const target = locateClaimInResume(props.resume, request.claim);
    if (!target) {
      // Never silently drop a claim: tell the user it could not be found.
      missing.value = request.claim;
      editing.value = null;
      return;
    }
    missing.value = null;
    if (request.action === "delete") {
      editing.value = null;
      emit("patch", { path: target.path, value: null });
      return;
    }
    startEdit(target);
  },
  { immediate: true },
);
</script>

<template>
  <div ref="root">
    <p v-if="missing" class="error-note mb-6" role="alert">
      <span class="block">
        无法在终稿中定位这条内容：<span class="font-medium">{{ missing.claim }}</span>
      </span>
      <span class="mt-1 block text-[12px] leading-5 opacity-90">
        请检查下面的简历正文手动处理，或回到事实核对列表确认知情。
      </span>
    </p>

    <div
      v-if="editing && editing.kind !== 'bullet'"
      data-claim-editor
      class="mb-6 border border-accent bg-accent-soft px-4 py-4"
    >
      <p class="text-[12px] tracking-[0.12em] text-ink-faint">
        正在修改 · {{ editing.label }}
      </p>
      <textarea
        v-model="draft"
        rows="3"
        class="mt-2 w-full border border-rule bg-surface px-3.5 py-2.5 text-[13.5px] leading-6 text-ink focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
        :disabled="disabled"
      ></textarea>
      <div class="mt-3 flex flex-wrap items-center gap-x-5 gap-y-2">
        <button
          type="button"
          class="btn-primary"
          :disabled="disabled || !draft.trim()"
          @click="saveEdit"
        >
          保存并重新核对
        </button>
        <button type="button" class="btn-quiet" :disabled="disabled" @click="cancelEdit">
          取消
        </button>
        <button type="button" class="btn-danger" :disabled="disabled" @click="deleteTarget">
          删除
        </button>
      </div>
    </div>

    <article class="border border-rule bg-surface px-5 py-7 sm:px-8">
      <header class="border-b border-rule pb-5">
        <h2 class="font-display text-2xl leading-tight text-ink">
          {{ resume.basics.name || "未填写姓名" }}
        </h2>
        <p v-if="resume.basics.headline" class="mt-1 text-[14px] leading-6 text-ink-soft">
          {{ resume.basics.headline }}
        </p>
        <p class="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[12.5px] text-ink-faint">
          <span v-if="resume.basics.email">{{ resume.basics.email }}</span>
          <span v-if="resume.basics.phone">{{ resume.basics.phone }}</span>
          <span v-if="resume.basics.city">{{ resume.basics.city }}</span>
        </p>
        <p
          v-if="resume.basics.links.length"
          class="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-[12.5px] text-ink-soft"
        >
          <span v-for="(link, index) in resume.basics.links" :key="`link-${index}`">
            {{ link }}
          </span>
        </p>
      </header>

      <section v-if="resume.summary" class="border-b border-rule py-5">
        <h3 class="text-[11.5px] tracking-[0.18em] text-ink-faint">概要</h3>
        <p class="mt-2 text-pretty text-[13.5px] leading-7 text-ink">
          {{ resume.summary }}
        </p>
      </section>

      <section v-if="resume.skills.length" class="border-b border-rule py-5">
        <h3 class="text-[11.5px] tracking-[0.18em] text-ink-faint">技能</h3>
        <div class="mt-2 space-y-2">
          <p
            v-for="(group, index) in resume.skills"
            :key="`skill-${index}`"
            class="text-[13.5px] leading-6 text-ink"
          >
            <span v-if="group.category" class="text-ink-soft">{{ group.category }}：</span>
            <span>{{ group.items.join(" · ") }}</span>
          </p>
        </div>
      </section>

      <section v-if="resume.experience.length" class="border-b border-rule py-5">
        <h3 class="text-[11.5px] tracking-[0.18em] text-ink-faint">工作经历</h3>
        <div class="mt-3 space-y-6">
          <article v-for="(item, index) in resume.experience" :key="`exp-${index}`">
            <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
              <h4 class="text-[14.5px] font-medium text-ink">
                {{ item.company }}
                <span v-if="item.title" class="font-normal text-ink-soft">· {{ item.title }}</span>
              </h4>
              <span class="text-[12px] text-ink-faint">
                {{ [item.start, item.end].filter(Boolean).join(" – ") }}
                <template v-if="item.location"> · {{ item.location }}</template>
              </span>
            </div>
            <ul v-if="item.bullets.length" class="mt-2 space-y-2">
              <li v-for="(bullet, bulletIndex) in item.bullets" :key="`exp-${index}-b-${bulletIndex}`">
                <div
                  v-if="isEditing(['resume', 'experience', index, 'bullets', bulletIndex])"
                  data-claim-editor
                  class="border border-accent bg-accent-soft px-3.5 py-3"
                >
                  <textarea
                    v-model="draft"
                    rows="3"
                    class="w-full border border-rule bg-surface px-3 py-2 text-[13px] leading-6 text-ink focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
                    :disabled="disabled"
                  ></textarea>
                  <div class="mt-2 flex flex-wrap items-center gap-x-4 gap-y-2">
                    <button
                      type="button"
                      class="btn-primary"
                      :disabled="disabled || !draft.trim()"
                      @click="saveEdit"
                    >
                      保存并重新核对
                    </button>
                    <button type="button" class="btn-quiet" :disabled="disabled" @click="cancelEdit">
                      取消
                    </button>
                    <button type="button" class="btn-danger" :disabled="disabled" @click="deleteTarget">
                      删除
                    </button>
                  </div>
                </div>
                <div v-else class="flex items-start justify-between gap-3">
                  <p class="text-pretty text-[13.5px] leading-6 text-ink">
                    <span class="mr-2 text-ink-faint">•</span>{{ bullet }}
                  </p>
                  <button
                    v-if="unsupportedClaimFor(bullet)"
                    type="button"
                    class="shrink-0 text-[12px] text-danger underline decoration-danger/40 underline-offset-4 hover:decoration-danger disabled:cursor-not-allowed disabled:opacity-50"
                    :disabled="disabled"
                    @click="startEdit(bulletTarget('experience', index, bulletIndex))"
                  >
                    修改
                  </button>
                </div>
              </li>
            </ul>
          </article>
        </div>
      </section>

      <section v-if="resume.projects.length" class="border-b border-rule py-5">
        <h3 class="text-[11.5px] tracking-[0.18em] text-ink-faint">项目</h3>
        <div class="mt-3 space-y-6">
          <article v-for="(item, index) in resume.projects" :key="`project-${index}`">
            <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
              <h4 class="text-[14.5px] font-medium text-ink">
                {{ item.name }}
                <span v-if="item.role" class="font-normal text-ink-soft">· {{ item.role }}</span>
              </h4>
              <span class="text-[12px] text-ink-faint">
                {{ [item.start, item.end].filter(Boolean).join(" – ") }}
              </span>
            </div>
            <p v-if="item.tech.length" class="mt-1 text-[12.5px] text-ink-soft">
              技术栈：{{ item.tech.join(" · ") }}
            </p>
            <ul v-if="item.bullets.length" class="mt-2 space-y-2">
              <li v-for="(bullet, bulletIndex) in item.bullets" :key="`project-${index}-b-${bulletIndex}`">
                <div
                  v-if="isEditing(['resume', 'projects', index, 'bullets', bulletIndex])"
                  data-claim-editor
                  class="border border-accent bg-accent-soft px-3.5 py-3"
                >
                  <textarea
                    v-model="draft"
                    rows="3"
                    class="w-full border border-rule bg-surface px-3 py-2 text-[13px] leading-6 text-ink focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
                    :disabled="disabled"
                  ></textarea>
                  <div class="mt-2 flex flex-wrap items-center gap-x-4 gap-y-2">
                    <button
                      type="button"
                      class="btn-primary"
                      :disabled="disabled || !draft.trim()"
                      @click="saveEdit"
                    >
                      保存并重新核对
                    </button>
                    <button type="button" class="btn-quiet" :disabled="disabled" @click="cancelEdit">
                      取消
                    </button>
                    <button type="button" class="btn-danger" :disabled="disabled" @click="deleteTarget">
                      删除
                    </button>
                  </div>
                </div>
                <div v-else class="flex items-start justify-between gap-3">
                  <p class="text-pretty text-[13.5px] leading-6 text-ink">
                    <span class="mr-2 text-ink-faint">•</span>{{ bullet }}
                  </p>
                  <button
                    v-if="unsupportedClaimFor(bullet)"
                    type="button"
                    class="shrink-0 text-[12px] text-danger underline decoration-danger/40 underline-offset-4 hover:decoration-danger disabled:cursor-not-allowed disabled:opacity-50"
                    :disabled="disabled"
                    @click="startEdit(bulletTarget('projects', index, bulletIndex))"
                  >
                    修改
                  </button>
                </div>
              </li>
            </ul>
          </article>
        </div>
      </section>

      <section v-if="resume.education.length" class="border-b border-rule py-5">
        <h3 class="text-[11.5px] tracking-[0.18em] text-ink-faint">教育经历</h3>
        <div class="mt-3 space-y-3">
          <div
            v-for="(item, index) in resume.education"
            :key="`edu-${index}`"
            class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1"
          >
            <p class="text-[13.5px] leading-6 text-ink">
              {{ item.school }}
              <span v-if="item.degree" class="text-ink-soft">· {{ item.degree }}</span>
              <span v-if="item.major" class="text-ink-soft">· {{ item.major }}</span>
            </p>
            <span class="text-[12px] text-ink-faint">
              {{ [item.start, item.end].filter(Boolean).join(" – ") }}
              <template v-if="item.gpa !== null && item.gpa !== ''"> · GPA {{ item.gpa }}</template>
            </span>
          </div>
        </div>
      </section>

      <section
        v-if="resume.certifications.length || resume.languages.length || resume.other.length"
        class="pt-5"
      >
        <div v-if="resume.certifications.length" class="mb-3">
          <h3 class="text-[11.5px] tracking-[0.18em] text-ink-faint">证书</h3>
          <p class="mt-1 text-[13.5px] leading-6 text-ink">
            {{ resume.certifications.join(" · ") }}
          </p>
        </div>
        <div v-if="resume.languages.length" class="mb-3">
          <h3 class="text-[11.5px] tracking-[0.18em] text-ink-faint">语言</h3>
          <p class="mt-1 text-[13.5px] leading-6 text-ink">
            {{ resume.languages.join(" · ") }}
          </p>
        </div>
        <div v-if="resume.other.length">
          <h3 class="text-[11.5px] tracking-[0.18em] text-ink-faint">其他</h3>
          <ul class="mt-1 space-y-1">
            <li
              v-for="(item, index) in resume.other"
              :key="`other-${index}`"
              class="text-[13.5px] leading-6 text-ink"
            >
              <span class="mr-2 text-ink-faint">•</span>{{ item }}
            </li>
          </ul>
        </div>
      </section>
    </article>
  </div>
</template>
