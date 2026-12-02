import { describe, expect, it } from "vitest";

import type { FactCheckClaim, ResumeJSON } from "../api/types";
import { claimTextMatches, locateClaimInResume } from "./claimLocation";

function claim(text: string): FactCheckClaim {
  return {
    claim: text,
    section: "experience",
    status: "unsupported",
    evidence: "",
    note: "",
  };
}

function resume(): ResumeJSON {
  return {
    basics: {
      name: "张三",
      headline: "后端工程师",
      email: "z@example.com",
      phone: "",
      city: "上海",
      links: [],
    },
    summary: "负责支付系统的后端开发。",
    skills: [{ category: "语言", items: ["Python", "TypeScript"] }],
    experience: [
      {
        company: "示例科技",
        title: "后端工程师",
        start: "2020",
        end: "至今",
        location: "上海",
        bullets: ["QPS 提升 300%", "负责订单系统"],
      },
    ],
    projects: [
      {
        name: "支付中台",
        role: "核心开发",
        start: "2022",
        end: "2023",
        bullets: ["支撑日均百万订单"],
        tech: ["Python"],
      },
    ],
    education: [
      {
        school: "示例大学",
        degree: "本科",
        major: "计算机",
        start: "2016",
        end: "2020",
        gpa: 3.8,
      },
    ],
    certifications: ["AWS"],
    languages: ["中文"],
    other: [],
  };
}

describe("claim location", () => {
  it("locates a bullet claim before summary and fields", () => {
    expect(locateClaimInResume(resume(), claim("QPS 提升 300%"))?.path).toEqual([
      "resume",
      "experience",
      0,
      "bullets",
      0,
    ]);
  });

  it("locates a summary claim", () => {
    expect(
      locateClaimInResume(resume(), claim("负责支付系统的后端开发"))?.path,
    ).toEqual(["resume", "summary"]);
  });

  it("does not throw when a previously located field was deleted", () => {
    // PATCH with value:null removes dict keys server-side, so a field that was
    // present on the previous render arrives here as undefined.
    const removed = resume() as unknown as Record<string, unknown>;
    delete removed.summary;
    delete (removed.basics as Record<string, unknown>).headline;
    delete (removed.experience as Record<string, unknown>[])[0].company;

    const deleted = removed as unknown as ResumeJSON;
    expect(() =>
      locateClaimInResume(deleted, claim("没有任何出处的表述")),
    ).not.toThrow();
    expect(
      locateClaimInResume(deleted, claim("没有任何出处的表述")),
    ).toBeNull();
    expect(locateClaimInResume(deleted, claim("QPS 提升 300%"))?.path).toEqual([
      "resume",
      "experience",
      0,
      "bullets",
      0,
    ]);
  });

  it("accepts containment but not very short fragments", () => {
    expect(claimTextMatches("通过缓存优化，QPS 提升 300%", "QPS 提升 300%")).toBe(
      true,
    );
    expect(claimTextMatches("负责订单系统", "负责")).toBe(false);
    expect(claimTextMatches(undefined, "QPS 提升 300%")).toBe(false);
    expect(claimTextMatches("QPS 提升 300%", null)).toBe(false);
  });
});
