import { describe, expect, it } from "vitest";

import type { Gap, ResumeJSON } from "../api/types";
import {
  buildRefOptions,
  buildSupplementItems,
  draftValid,
  emptyDraft,
  isPendingTarget,
  targetConfirmed,
  type GapDraft,
} from "./supplements";

function gap(id: string): Gap {
  return {
    id,
    requirement: `要求 ${id}`,
    severity: "important",
    why_it_matters: "",
    interview_risk: "",
    ask_user: "",
    suggested_supplement_hint: "",
  };
}

function draft(partial: Partial<GapDraft> = {}): GapDraft {
  return { ...emptyDraft(), answer: "真实发生过的补充", ...partial };
}

function resume(): ResumeJSON {
  return {
    basics: {
      name: "张三",
      headline: "",
      email: "",
      phone: "",
      city: "",
      links: [],
    },
    summary: "",
    skills: [],
    experience: [
      {
        company: "示例科技",
        title: "后端工程师",
        start: "2020",
        end: "至今",
        location: "",
        bullets: [],
      },
    ],
    projects: [
      {
        name: "支付中台",
        role: "",
        start: "",
        end: "",
        bullets: [],
        tech: [],
      },
    ],
    education: [],
    certifications: [],
    languages: [],
    other: [],
  };
}

describe("supplement item building", () => {
  it("requires company/title/start/end and the checkbox for a new experience", () => {
    expect(draftValid(draft({ targetType: "new_experience" }))).toBe(false);

    const complete = draft({
      targetType: "new_experience",
      confirmedTrue: true,
      newExperience: {
        company: "新公司",
        title: "新职位",
        start: "2023.01",
        end: "2023.12",
        bullets: ["做了 X"],
      },
    });
    expect(draftValid(complete)).toBe(true);

    const noCheckbox = draft({
      targetType: "new_experience",
      confirmedTrue: false,
      newExperience: {
        company: "新公司",
        title: "新职位",
        start: "2023.01",
        end: "2023.12",
        bullets: [],
      },
    });
    expect(draftValid(noCheckbox)).toBe(false);
    expect(targetConfirmed(noCheckbox)).toBe(false);

    const [item] = buildSupplementItems([gap("g1")], { g1: complete }, "");
    expect(item.target?.type).toBe("new_experience");
    expect(item.target?.new_experience?.company).toBe("新公司");
    expect(item.confirmed_true).toBe(true);
  });

  it("marks existing/project answers without a ref as 待确认 and unconfirmed", () => {
    for (const targetType of ["existing", "project"] as const) {
      const pending = draft({ targetType });
      expect(isPendingTarget(pending)).toBe(true);
      expect(targetConfirmed(pending)).toBe(false);

      const [item] = buildSupplementItems([gap("g1")], { g1: pending }, "");
      expect(item.target?.type).toBe(targetType);
      expect(item.target?.ref).toBeNull();
      expect(item.confirmed_true).toBe(false);
    }
  });

  it("confirms an existing/project answer that points at a concrete item", () => {
    const located = draft({ targetType: "project", ref: "project[0]" });
    expect(isPendingTarget(located)).toBe(false);

    const [item] = buildSupplementItems([gap("g1")], { g1: located }, "");
    expect(item.target?.type).toBe("project");
    expect(item.target?.ref).toBe("project[0]");
    expect(item.confirmed_true).toBe(true);
  });

  it("treats skill targets as located by definition", () => {
    const skill = draft({ targetType: "skill" });
    const [item] = buildSupplementItems([gap("g1")], { g1: skill }, "");
    expect(item.target?.type).toBe("skill");
    expect(item.target?.ref).toBeNull();
    expect(item.confirmed_true).toBe(true);
  });

  it("skips empty answers and keeps the global answer as gap_id global", () => {
    const empty = draft({ answer: "   " });
    const items = buildSupplementItems([gap("g1")], { g1: empty }, "漏写的项目");
    expect(items).toHaveLength(1);
    expect(items[0].gap_id).toBe("global");
    expect(items[0].answer).toBe("漏写的项目");
    expect(items[0].target?.type).toBe("existing");
    expect(items[0].confirmed_true).toBe(true);
  });
});

describe("ref options", () => {
  it("builds experience and project choices from the resume", () => {
    const options = buildRefOptions(resume());
    expect(options).toContainEqual({
      value: "experience[0]",
      label: "示例科技 · 后端工程师",
      kind: "experience",
    });
    expect(options).toContainEqual({
      value: "project[0]",
      label: "支付中台",
      kind: "project",
    });
  });

  it("returns no options without a resume", () => {
    expect(buildRefOptions(null)).toEqual([]);
  });
});
