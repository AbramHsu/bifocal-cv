import type {
  Gap,
  NewExperience,
  ResumeJSON,
  SupplementIn,
  SupplementTarget,
} from "../api/types";

export type SupplementTargetType =
  | "existing"
  | "project"
  | "skill"
  | "new_experience";

export interface GapDraft {
  answer: string;
  targetType: SupplementTargetType;
  ref: string | null;
  newExperience: NewExperience;
  confirmedTrue: boolean;
}

export interface SupplementRefOption {
  value: string;
  label: string;
  kind: "experience" | "project";
}

export function emptyDraft(): GapDraft {
  return {
    answer: "",
    targetType: "existing",
    ref: null,
    newExperience: { company: "", title: "", start: "", end: "", bullets: [] },
    confirmedTrue: false,
  };
}

/**
 * Build the placement options shown in ``GapCard``.
 *
 * Values use ``experience[i]`` / ``project[i]`` so the rewrite prompt can
 * resolve the exact item against the ResumeJSON it already receives; labels
 * stay human-readable.
 */
export function buildRefOptions(
  resume: ResumeJSON | null | undefined,
): SupplementRefOption[] {
  if (!resume) return [];
  const options: SupplementRefOption[] = [];

  for (let index = 0; index < resume.experience.length; index += 1) {
    const item = resume.experience[index];
    const company = item?.company?.trim() || "未命名公司";
    const title = item?.title?.trim() || "未填写职位";
    options.push({
      value: `experience[${index}]`,
      label: `${company} · ${title}`,
      kind: "experience",
    });
  }

  for (let index = 0; index < resume.projects.length; index += 1) {
    const item = resume.projects[index];
    const name = item?.name?.trim() || `项目 ${index + 1}`;
    options.push({
      value: `project[${index}]`,
      label: name,
      kind: "project",
    });
  }

  return options;
}

export function draftValid(draft: GapDraft): boolean {
  if (!draft.answer.trim()) return true;
  if (draft.targetType !== "new_experience") return true;
  const item = draft.newExperience;
  return Boolean(
    item.company.trim() &&
      item.title.trim() &&
      item.start.trim() &&
      item.end.trim() &&
      draft.confirmedTrue,
  );
}

/** An answer pointing at existing experience/project but no concrete item. */
export function isPendingTarget(draft: GapDraft): boolean {
  if (!draft.answer.trim()) return false;
  if (draft.targetType !== "existing" && draft.targetType !== "project") {
    return false;
  }
  return !draft.ref;
}

export function targetConfirmed(draft: GapDraft): boolean {
  if (draft.targetType === "existing" || draft.targetType === "project") {
    return Boolean(draft.ref);
  }
  if (draft.targetType === "skill") {
    return true;
  }
  return draft.confirmedTrue;
}

function buildTarget(draft: GapDraft): SupplementTarget {
  if (draft.targetType === "new_experience") {
    const item = draft.newExperience;
    return {
      type: "new_experience",
      ref: null,
      new_experience: {
        company: item.company.trim(),
        title: item.title.trim(),
        start: item.start.trim(),
        end: item.end.trim(),
        bullets: item.bullets.map((line) => line.trim()).filter(Boolean),
      },
    };
  }

  const ref = draft.ref?.trim() ?? "";
  return {
    type: draft.targetType,
    ref: ref || null,
    new_experience: null,
  };
}

/**
 * Turn the one-page draft set into the single ``POST /supplements`` payload.
 *
 * Existing-experience and project answers only enter the rewrite when they
 * point at a concrete item; otherwise they are saved as 待确认
 * (``confirmed_true: false``) and the backend excludes them from evidence.
 * Skill answers are located by definition and new experiences keep the
 * user's explicit checkbox.
 */
export function buildSupplementItems(
  gaps: Gap[],
  drafts: Record<string, GapDraft>,
  globalAnswer: string,
): SupplementIn[] {
  const items: SupplementIn[] = [];

  for (const gap of gaps) {
    const draft = drafts[gap.id];
    if (!draft) continue;
    const answer = draft.answer.trim();
    if (!answer) continue;

    items.push({
      gap_id: gap.id,
      answer,
      source: "user",
      target: buildTarget(draft),
      confirmed_true: targetConfirmed(draft),
    });
  }

  const global = globalAnswer.trim();
  if (global) {
    // The catch-all answer is the user's own statement of extra experience and
    // is not attached to a specific gap, so it stays confirmed as before.
    items.push({
      gap_id: "global",
      answer: global,
      source: "user",
      target: { type: "existing", ref: null, new_experience: null },
      confirmed_true: true,
    });
  }

  return items;
}
