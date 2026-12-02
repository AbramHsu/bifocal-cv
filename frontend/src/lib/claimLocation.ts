import type { FactCheckClaim, ResumeJSON } from "../api/types";

export interface ClaimTarget {
  path: (string | number)[];
  text: string;
  kind: "bullet" | "summary" | "field";
  label: string;
}

function safeString(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function safeArray(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function asRecord(value: unknown): Record<string, unknown> {
  return typeof value === "object" && value !== null
    ? (value as Record<string, unknown>)
    : {};
}

export function normalizeClaimText(value: unknown): string {
  return safeString(value).replace(/\s+/g, "").toLowerCase();
}

// A fact-check claim can be the whole bullet or a fragment of it, so accept
// either direction of containment. Short fragments ("负责") are too ambiguous
// to locate safely and are left unmatched rather than editing the wrong line.
export function claimTextMatches(text: unknown, claim: unknown): boolean {
  const left = normalizeClaimText(text);
  const right = normalizeClaimText(claim);
  if (!left || !right) return false;
  if (left === right) return true;
  const shorter = left.length <= right.length ? left : right;
  return shorter.length >= 4 && (left.includes(right) || right.includes(left));
}

function findInArray(
  values: unknown,
  wanted: string,
  basePath: (string | number)[],
  label: string,
): ClaimTarget | null {
  const items = safeArray(values);
  for (let index = 0; index < items.length; index += 1) {
    if (claimTextMatches(items[index], wanted)) {
      return {
        path: [...basePath, index],
        text: safeString(items[index]),
        kind: "field",
        label,
      };
    }
  }
  return null;
}

/**
 * Locate a claim's text in the optimized resume.
 *
 * Bullets are searched first (that is where the inline editor lives), then the
 * summary and the remaining single-value fields. Every scalar is coerced
 * defensively: a PATCH with ``value: null`` removes the dict key server-side,
 * so a field that existed on the previous render can be ``undefined`` here.
 */
export function locateClaimText(
  resume: ResumeJSON | null | undefined,
  claimText: string | null | undefined,
): ClaimTarget | null {
  const source = (resume ?? {}) as Partial<ResumeJSON>;
  const wanted = safeString(claimText);
  if (!wanted) return null;

  const experience = safeArray(source.experience);
  for (let index = 0; index < experience.length; index += 1) {
    const item = asRecord(experience[index]);
    const bullets = safeArray(item.bullets);
    for (let bullet = 0; bullet < bullets.length; bullet += 1) {
      const text = safeString(bullets[bullet]);
      if (claimTextMatches(text, wanted)) {
        return {
          path: ["resume", "experience", index, "bullets", bullet],
          text,
          kind: "bullet",
          label: safeString(item.company) || safeString(item.title) || "工作经历",
        };
      }
    }
  }

  const projects = safeArray(source.projects);
  for (let index = 0; index < projects.length; index += 1) {
    const item = asRecord(projects[index]);
    const bullets = safeArray(item.bullets);
    for (let bullet = 0; bullet < bullets.length; bullet += 1) {
      const text = safeString(bullets[bullet]);
      if (claimTextMatches(text, wanted)) {
        return {
          path: ["resume", "projects", index, "bullets", bullet],
          text,
          kind: "bullet",
          label: safeString(item.name) || "项目",
        };
      }
    }
  }

  const summary = safeString(source.summary);
  if (claimTextMatches(summary, wanted)) {
    return {
      path: ["resume", "summary"],
      text: summary,
      kind: "summary",
      label: "概要",
    };
  }

  const basics = asRecord(source.basics);
  const BASIC_FIELDS: [string, string][] = [
    ["name", "姓名"],
    ["headline", "一句话介绍"],
    ["email", "邮箱"],
    ["phone", "电话"],
    ["city", "城市"],
  ];
  for (const [key, label] of BASIC_FIELDS) {
    const text = safeString(basics[key]);
    if (claimTextMatches(text, wanted)) {
      return {
        path: ["resume", "basics", key],
        text,
        kind: "field",
        label: `基本信息 · ${label}`,
      };
    }
  }

  const link = findInArray(
    basics.links,
    wanted,
    ["resume", "basics", "links"],
    "基本信息 · 链接",
  );
  if (link) return link;

  const skills = safeArray(source.skills);
  for (let index = 0; index < skills.length; index += 1) {
    const group = asRecord(skills[index]);
    const category = safeString(group.category);
    const skill = findInArray(
      group.items,
      wanted,
      ["resume", "skills", index, "items"],
      `技能 · ${category || "未分类"}`,
    );
    if (skill) return skill;
  }

  for (let index = 0; index < experience.length; index += 1) {
    const item = asRecord(experience[index]);
    const itemLabel = `工作经历 · ${
      safeString(item.company) || safeString(item.title) || "未命名"
    }`;
    for (const key of ["company", "title", "location", "start", "end"]) {
      const text = safeString(item[key]);
      if (claimTextMatches(text, wanted)) {
        return {
          path: ["resume", "experience", index, key],
          text,
          kind: "field",
          label: itemLabel,
        };
      }
    }
  }

  for (let index = 0; index < projects.length; index += 1) {
    const item = asRecord(projects[index]);
    const itemLabel = `项目 · ${safeString(item.name) || "未命名"}`;
    for (const key of ["name", "role", "start", "end"]) {
      const text = safeString(item[key]);
      if (claimTextMatches(text, wanted)) {
        return {
          path: ["resume", "projects", index, key],
          text,
          kind: "field",
          label: itemLabel,
        };
      }
    }
    const tech = findInArray(
      item.tech,
      wanted,
      ["resume", "projects", index, "tech"],
      `${itemLabel} · 技术栈`,
    );
    if (tech) return tech;
  }

  const education = safeArray(source.education);
  for (let index = 0; index < education.length; index += 1) {
    const item = asRecord(education[index]);
    const itemLabel = `教育经历 · ${safeString(item.school) || "未命名"}`;
    for (const key of ["school", "degree", "major", "start", "end"]) {
      const text = safeString(item[key]);
      if (claimTextMatches(text, wanted)) {
        return {
          path: ["resume", "education", index, key],
          text,
          kind: "field",
          label: itemLabel,
        };
      }
    }
    const gpa = item.gpa;
    if (typeof gpa === "string" || typeof gpa === "number") {
      const text = String(gpa);
      if (claimTextMatches(text, wanted)) {
        return {
          path: ["resume", "education", index, "gpa"],
          text,
          kind: "field",
          label: `${itemLabel} · GPA`,
        };
      }
    }
  }

  const collections: [unknown, string, string][] = [
    [source.certifications, "certifications", "证书"],
    [source.languages, "languages", "语言"],
    [source.other, "other", "其他"],
  ];
  for (const [values, key, label] of collections) {
    const target = findInArray(values, wanted, ["resume", key], label);
    if (target) return target;
  }

  return null;
}

export function locateClaimInResume(
  resume: ResumeJSON | null | undefined,
  claim: FactCheckClaim | null | undefined,
): ClaimTarget | null {
  if (!resume || !claim) return null;
  return locateClaimText(resume, claim.claim);
}
