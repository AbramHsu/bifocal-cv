import { expect, test, type Page, type Route } from "@playwright/test";

import type {
  FactCheckReport,
  InterviewPrep,
  JdAnalysis,
  MatchReport,
  OptimizedResume,
  ResumeJSON,
  SessionDetail,
  SessionStatus,
  Supplement,
} from "../src/api/types";

/**
 * Browser happy path with the whole backend mocked.
 *
 * The mock keeps one mutable `SessionDetail` and advances it through the same
 * status chain the real backend uses:
 * created → resume_ready → jd_ready → context_ready → analyzed →
 * supplemented → rewritten → checked → prepped.
 *
 * All content is fictional (人名/公司均为虚构) and no request reaches the real
 * backend: the Vite proxy is never given a chance to forward an /api call.
 */

const SESSION_ID = "7f3c2a10-5b4d-4e6f-8a9b-0c1d2e3f4a5b";
const FIXED_TIME = "2026-12-02T08:00:00+00:00";

const RESUME: ResumeJSON = {
  basics: {
    name: "张三",
    headline: "后端工程师",
    email: "zhangsan@example.com",
    phone: "138-0000-0000",
    city: "上海",
    links: [],
  },
  summary: "五年后端开发经验，专注高并发交易系统与订单服务。",
  skills: [
    { category: "编程语言", items: ["Python", "Go"] },
    { category: "存储", items: ["MySQL", "Redis", "Kafka"] },
  ],
  experience: [
    {
      company: "A 科技有限公司",
      title: "后端工程师",
      start: "2020-01",
      end: "2023-01",
      location: "上海",
      bullets: ["主导订单服务优化，QPS 提升 20%。"],
    },
  ],
  projects: [],
  education: [],
  certifications: [],
  languages: [],
  other: [],
};

const JD: JdAnalysis = {
  title: "高级后端工程师",
  company: "B 电商有限公司",
  seniority: "高级",
  domain: "交易与订单",
  responsibilities: [{ text: "负责订单核心链路的研发与稳定性建设。", basis: "explicit" }],
  must_have: [
    { id: "m1", text: "熟练使用 Python 或 Go。", category: "skill", basis: "explicit" },
  ],
  nice_to_have: [
    { id: "n1", text: "有 Kubernetes 落地经验。", category: "skill", basis: "explicit" },
  ],
  hard_constraints: [],
  keywords: ["Python", "订单", "高并发"],
  signals: [],
};

const REPORT: MatchReport = {
  screening: {
    score: 82,
    verdict: "high",
    subscores: [
      {
        id: "hard_constraints",
        score: 90,
        rationale: "工作地点与年限要求均满足。",
        evidence: ["上海（基本信息）", "五年后端开发经验（概要）"],
      },
    ],
    blockers: [],
  },
  competitiveness: {
    score: 71,
    verdict: "medium",
    subscores: [
      {
        id: "impact_metrics",
        score: 70,
        rationale: "有量化结果，但数量偏少。",
        evidence: ["QPS 提升 20%（工作经历）"],
      },
    ],
  },
  summary: "整体匹配度较高，主要缺口是 Kubernetes 的实际落地经验。",
  matches: [
    {
      requirement_id: "m1",
      requirement: "熟练使用 Python 或 Go。",
      resume_quote: "主导订单服务优化，QPS 提升 20%。",
      resume_section: "工作经历 / A 科技有限公司",
      strength: "strong",
      why: "技能与工作经历都直接对应。",
    },
  ],
  gaps: [
    {
      id: "g1",
      requirement: "有 Kubernetes 落地经验。",
      severity: "important",
      why_it_matters: "团队使用 Kubernetes 部署核心服务，面试会追问实际经验。",
      interview_risk: "面试官可能追问集群排障与发布流程。",
      ask_user: "你是否有 Kubernetes 的实际使用经验？",
      suggested_supplement_hint: "只写真实做过的部分；没有就留空。",
    },
  ],
};

const OPTIMIZED: OptimizedResume = {
  version: 1,
  resume: {
    ...RESUME,
    summary: "五年后端开发经验，主导订单服务优化使 QPS 提升 20%。",
  },
  change_log: [
    {
      section: "概要",
      before: "五年后端开发经验，专注高并发交易系统与订单服务。",
      after: "五年后端开发经验，主导订单服务优化使 QPS 提升 20%。",
      reason: "把已有的量化结果前置，便于招聘官快速看到证据。",
      type: "rewrite",
    },
  ],
  notes: [],
};

const FACT_CHECK: FactCheckReport = {
  claims: [
    {
      claim: "主导订单服务优化，QPS 提升 20%。",
      section: "experience[0].bullets[0]",
      status: "supported",
      evidence: "简历原文",
      note: "",
    },
  ],
  summary: { supported: 1, derived: 0, unsupported: 0 },
  repaired: false,
  acknowledged_at: null,
};

const INTERVIEW: InterviewPrep = {
  priority_gaps: [
    {
      area: "Kubernetes 实践",
      why: "JD 明确要求容器化落地经验，简历只有间接提及。",
      how: "整理一次真实的服务部署与排障过程，讲清楚自己的职责边界。",
    },
  ],
  likely_questions: [
    {
      question: "请介绍一次你主导的高并发优化。",
      why_asked: "岗位核心是高并发订单链路。",
      how_to_answer: "用 STAR 结构讲清背景、定位过程、改动与量化结果。",
      evidence_to_prepare: ["订单服务 QPS 提升 20%"],
    },
  ],
  capability_plan: [
    {
      area: "容器化部署",
      why: "团队使用 Kubernetes，需要补齐生产实践。",
      how_to_build: "在测试集群完成一次滚动发布与故障演练并记录过程。",
      timeframe: "1 个月",
    },
  ],
};

function baseDetail(overrides: Partial<SessionDetail> = {}): SessionDetail {
  return {
    id: SESSION_ID,
    title: "高级后端工程师",
    status: "created",
    input_revision: 0,
    created_at: FIXED_TIME,
    updated_at: FIXED_TIME,
    resume: null,
    jd: null,
    context: null,
    report: null,
    supplements: [],
    optimized: null,
    fact_check: null,
    interview_prep: null,
    ...overrides,
  };
}

function fulfillJson(route: Route, body: unknown, status = 200): Promise<void> {
  return route.fulfill({
    status,
    contentType: "application/json",
    body: JSON.stringify(body),
  });
}

function requestBody(route: Route): Record<string, unknown> {
  const raw = route.request().postData();
  if (!raw) return {};
  try {
    const parsed: unknown = JSON.parse(raw);
    return typeof parsed === "object" && parsed !== null
      ? (parsed as Record<string, unknown>)
      : {};
  } catch {
    return {};
  }
}

async function installApiMocks(page: Page): Promise<void> {
  let detail = baseDetail();

  const advance = (
    status: SessionStatus,
    revision: number,
    patch: Partial<SessionDetail> = {},
  ): SessionDetail => {
    detail = { ...detail, ...patch, status, input_revision: revision };
    return detail;
  };

  await page.route("**/*", async (route) => {
    const url = route.request().url();
    // Match the backend namespace only. Excluding /src/api/ is required in dev:
    // Vite serves the frontend's own API client module from /src/api/client.ts,
    // and a plain includes("/api/") check would answer it with JSON.
    if (!url.includes("/api/") || url.includes("/src/api/")) {
      await route.fallback();
      return;
    }

    const request = route.request();
    const method = request.method();
    const path = new URL(url).pathname;

    if (path === "/api/sessions" && method === "GET") {
      return fulfillJson(route, []);
    }
    if (path === "/api/sessions" && method === "POST") {
      detail = baseDetail();
      return fulfillJson(route, detail);
    }

    const match = /^\/api\/sessions\/([^/]+)(?:\/(.+))?\/?$/.exec(path);
    if (!match || decodeURIComponent(match[1]) !== SESSION_ID) {
      return fulfillJson(
        route,
        { error: { code: "unmocked", message: `未模拟的请求：${method} ${path}` } },
        500,
      );
    }
    const action = match[2] ?? "";

    if (action === "" && method === "GET") {
      return fulfillJson(route, detail);
    }

    if (action === "resume-text" && method === "POST") {
      return fulfillJson(
        route,
        advance("resume_ready", 1, {
          resume: { json: RESUME, parse_status: "ok", original_filename: "" },
        }),
      );
    }

    if (action === "jd" && method === "POST") {
      return fulfillJson(
        route,
        advance("jd_ready", 2, {
          jd: { json: JD, raw_text: "招高级后端工程师，要求 Python 或 Go，了解 Kubernetes 优先。" },
        }),
      );
    }

    if (action === "jd" && method === "PUT") {
      const edited = requestBody(route) as unknown as JdAnalysis;
      return fulfillJson(
        route,
        advance("jd_ready", 3, {
          jd: { json: { ...JD, ...edited }, raw_text: detail.jd?.raw_text ?? "" },
        }),
      );
    }

    if (action === "context" && method === "POST") {
      const body = requestBody(route);
      const text = typeof body.text === "string" ? body.text : "";
      return fulfillJson(route, advance("context_ready", 4, { context: { text } }));
    }

    if (action === "analyze" && method === "POST") {
      return fulfillJson(route, advance("analyzed", 4, { report: REPORT }));
    }

    if (action === "report" && method === "GET") {
      return fulfillJson(route, REPORT);
    }

    if (action === "supplements" && method === "POST") {
      const items = requestBody(route).items;
      return fulfillJson(
        route,
        advance("supplemented", 4, {
          supplements: Array.isArray(items) ? (items as Supplement[]) : [],
        }),
      );
    }

    if (action === "rewrite" && method === "POST") {
      return fulfillJson(
        route,
        advance("rewritten", 4, { optimized: OPTIMIZED, fact_check: null }),
      );
    }

    if (action === "fact-check" && method === "POST") {
      return fulfillJson(route, advance("checked", 4, { fact_check: FACT_CHECK }));
    }

    if (action === "fact-check/acknowledge" && method === "POST") {
      detail = {
        ...detail,
        fact_check: detail.fact_check
          ? { ...detail.fact_check, acknowledged_at: FIXED_TIME }
          : null,
      };
      return route.fulfill({ status: 204, body: "" });
    }

    if (action === "interview-prep" && method === "POST") {
      return fulfillJson(route, advance("prepped", 4, { interview_prep: INTERVIEW }));
    }

    return fulfillJson(
      route,
      { error: { code: "unmocked", message: `未模拟的请求：${method} ${path}` } },
      500,
    );
  });
}

test("home → intake → report → supplement → final → interview prep", async ({ page }) => {
  await installApiMocks(page);

  // Home: empty history, start a new analysis.
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "分析记录", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "新建分析" }).first().click();

  // Step 1: paste the resume.
  await expect(page.getByRole("heading", { name: "第一步 · 上传简历" })).toBeVisible();
  await page.getByRole("tab", { name: "粘贴文本" }).click();
  await page.locator("#resume-text").fill("张三\n后端工程师\nQPS 提升 20%");
  await page.getByRole("button", { name: "解析简历" }).click();

  // Step 2: paste the JD once the resume is ready.
  await expect(page.getByRole("heading", { name: "第二步 · 粘贴岗位 JD" })).toBeVisible();
  await page.locator("#jd-text").fill("招高级后端工程师，要求 Python，了解 Kubernetes 优先。");
  await page.getByRole("button", { name: "解析岗位 JD" }).click();

  // Review the extracted JD, then skip the optional context and analyze.
  await expect(page.getByRole("heading", { name: "第二步 · 核对岗位要求" })).toBeVisible();
  await page.getByRole("button", { name: "保存并继续" }).click();
  await expect(
    page.getByRole("heading", { name: /第三步 · 补充你对公司/ }),
  ).toBeVisible();
  await page.getByRole("button", { name: "开始分析" }).click();

  // Report: both lenses are rendered.
  await expect(page).toHaveURL(new RegExp(`/sessions/${SESSION_ID}/report$`));
  await expect(page.getByRole("heading", { name: "过筛概率" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "面试竞争力" })).toBeVisible();
  await expect(page.getByText("82", { exact: true })).toBeVisible();
  await expect(page.getByText("71", { exact: true })).toBeVisible();
  await expect(page.getByText("有 Kubernetes 落地经验。")).toBeVisible();

  // Answer the single gap and submit.
  await page
    .locator("#gap-answer-g1")
    .fill("在测试环境用 Kubernetes 部署过一次服务，负责镜像与滚动发布。");
  await page.getByRole("button", { name: "提交补充并生成终稿" }).click();

  // Final: the rewrite is checked automatically, then export is unlocked.
  await expect(page).toHaveURL(new RegExp(`/sessions/${SESSION_ID}/final$`));
  await expect(page.getByText("终稿版本 v1")).toBeVisible();
  await expect(page.getByRole("heading", { name: "终稿预览" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "事实核对" })).toBeVisible();
  await expect(page.getByText("主导订单服务优化，QPS 提升 20%。").first()).toBeVisible();

  const docx = page.getByRole("button", { name: "下载 DOCX" });
  const pdf = page.getByRole("button", { name: "下载 PDF" });
  await expect(docx).toBeVisible();
  await expect(docx).toBeEnabled();
  await expect(pdf).toBeVisible();
  await expect(pdf).toBeEnabled();

  // Open interview prep from the final view.
  await page.getByRole("link", { name: "面试准备" }).click();
  await expect(page).toHaveURL(new RegExp(`/sessions/${SESSION_ID}/interview$`));
  await expect(page.getByRole("heading", { name: "优先补强的能力" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Kubernetes 实践" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "可能的问题" })).toBeVisible();
});
