import fs from "node:fs";
import path from "node:path";

import { expect, test, type Page, type Route } from "@playwright/test";

import type {
  FactCheckReport,
  InterviewPrep,
  JdAnalysis,
  JdFile,
  LlmSettings,
  MatchReport,
  OptimizedResume,
  ResumeFile,
  ResumeJSON,
  SessionDetail,
  SessionSummary,
} from "../src/api/types";

/**
 * Regenerates the screenshots used by README.md / README.en.md.
 *
 * Run it explicitly:
 *   CAPTURE=1 npx playwright test e2e/screenshots.spec.ts
 *
 * (On Windows PowerShell: `$env:CAPTURE="1"; npx playwright test e2e/screenshots.spec.ts`.)
 * The suite is skipped otherwise so the normal e2e run stays fast.
 *
 * All content is fictional and every API call is mocked.
 */

const FIXED_TIME = "2026-12-02T09:30:00+00:00";
const REPORT_ID = "8a41c7d2-1f3e-4b6a-9c55-2e7d8f0a1b2c";
const FINAL_ID = "b6e2f914-3c7a-4d18-8f20-5a9c3e1d7b64";
const INTERVIEW_ID = "d2c58b30-7a91-4e6c-a0f4-9b18d3e5c720";
const HISTORY_ID = "f0a9e6c4-2b85-4d31-9c76-1e8a5b2d4f03";

const OUT_DIR = path.join(process.cwd(), "..", "docs", "screenshots");

const RESUME: ResumeJSON = {
  basics: {
    name: "林知远",
    headline: "高级后端工程师",
    email: "zhiyuan.lin@example.com",
    phone: "138-0000-0000",
    city: "上海",
    links: ["github.com/zhiyuan-lin"],
  },
  summary:
    "6 年后端开发经验，专注交易与订单系统，主导过日订单量 300 万的服务重构。",
  skills: [
    { category: "编程语言", items: ["Python", "Go"] },
    { category: "数据与消息", items: ["MySQL", "Redis", "Kafka"] },
    { category: "基础设施", items: ["Kubernetes", "Prometheus", "Docker"] },
  ],
  experience: [
    {
      company: "星野科技",
      title: "高级后端工程师",
      start: "2021.03",
      end: "至今",
      location: "上海",
      bullets: [
        "主导订单服务重构，P99 延迟从 420ms 降到 180ms，QPS 提升 45%。",
        "搭建 Kubernetes 发布流水线，把上线时间从 40 分钟缩短到 8 分钟。",
        "设计对账自动化方案，每月节省约 20 小时人工。",
      ],
    },
    {
      company: "云帆网络",
      title: "后端工程师",
      start: "2018.07",
      end: "2021.02",
      location: "杭州",
      bullets: [
        "负责支付回调与风控链路，日均处理 120 万笔交易。",
        "引入 Redis 缓存与异步队列，峰值吞吐提升 3 倍。",
      ],
    },
  ],
  projects: [
    {
      name: "订单可观测平台",
      role: "技术负责人",
      start: "2022.06",
      end: "2022.12",
      tech: ["Go", "Prometheus", "Grafana"],
      bullets: [
        "统一 12 个核心服务的指标与告警，故障定位时间从 30 分钟降到 5 分钟。",
      ],
    },
  ],
  education: [
    {
      school: "浙江大学",
      degree: "本科",
      major: "计算机科学与技术",
      start: "2014",
      end: "2018",
      gpa: "3.8",
    },
  ],
  certifications: ["AWS Certified Solutions Architect – Associate"],
  languages: ["中文（母语）", "英语（工作交流）"],
  other: ["技术博客 60+ 篇，累计阅读 10 万+"],
};

const JD: JdAnalysis = {
  title: "高级后端工程师",
  company: "青屿电商",
  seniority: "高级",
  domain: "交易与订单",
  responsibilities: [
    { text: "负责订单核心链路的研发、稳定性与性能治理。", basis: "explicit" },
    { text: "推动跨团队的技术方案落地。", basis: "explicit" },
  ],
  must_have: [
    { id: "m1", text: "熟练使用 Python 或 Go。", category: "skill", basis: "explicit" },
    { id: "m2", text: "有高并发交易系统经验。", category: "experience", basis: "explicit" },
    { id: "m3", text: "熟悉 Kubernetes 与云原生部署。", category: "skill", basis: "inferred" },
  ],
  nice_to_have: [
    { id: "n1", text: "有可观测性平台建设经验。", category: "experience", basis: "explicit" },
    { id: "n2", text: "有技术博客或公开分享。", category: "other", basis: "explicit" },
  ],
  hard_constraints: [
    { id: "h1", text: "工作地点：上海。", type: "location", basis: "explicit" },
  ],
  keywords: ["Python", "Go", "高并发", "订单", "Kubernetes"],
  signals: [],
};

const REPORT: MatchReport = {
  screening: {
    score: 86,
    verdict: "high",
    subscores: [
      {
        id: "hard_constraints",
        score: 92,
        rationale: "工作地点与年限要求均满足。",
        evidence: ["上海（基本信息）", "6 年后端开发经验（概要）"],
      },
      {
        id: "must_have_coverage",
        score: 88,
        rationale: "Python、Go 与高并发订单经验都有直接证据。",
        evidence: ["Python / Go（技能）", "订单服务重构（工作经历）"],
      },
      {
        id: "ats_readability",
        score: 90,
        rationale: "单列结构、标准标题，关键技能可被解析。",
        evidence: ["工作经历 · 星野科技"],
      },
      {
        id: "seniority_fit",
        score: 78,
        rationale: "年限与职级匹配，团队规模信息略少。",
        evidence: ["高级后端工程师（工作经历）"],
      },
    ],
    blockers: [],
  },
  competitiveness: {
    score: 74,
    verdict: "medium",
    subscores: [
      {
        id: "impact_metrics",
        score: 82,
        rationale: "订单重构有明确指标与前后对比。",
        evidence: ["P99 延迟 420ms → 180ms", "QPS 提升 45%"],
      },
      {
        id: "scope_ownership",
        score: 70,
        rationale: "主导过服务重构，跨团队推动证据偏少。",
        evidence: ["技术负责人（项目）"],
      },
      {
        id: "domain_fit",
        score: 88,
        rationale: "交易与订单领域与岗位高度相关。",
        evidence: ["支付回调与风控链路（工作经历）"],
      },
      {
        id: "differentiation",
        score: 62,
        rationale: "缺少可复用的方法论沉淀。",
        evidence: ["技术博客（其他）"],
      },
    ],
  },
  summary:
    "整体匹配度较高：订单与高并发经验可以直接迁移。面试前优先补强跨团队推动与业务结果，Kubernetes 需要准备真实的排障案例。",
  matches: [
    {
      requirement_id: "m1",
      requirement: "熟练使用 Python 或 Go。",
      resume_quote: "主导订单服务重构，P99 延迟从 420ms 降到 180ms，QPS 提升 45%。",
      resume_section: "工作经历 / 星野科技",
      strength: "strong",
      why: "语言与高并发场景都有可核对的原文证据。",
    },
    {
      requirement_id: "m2",
      requirement: "有高并发交易系统经验。",
      resume_quote: "负责支付回调与风控链路，日均处理 120 万笔交易。",
      resume_section: "工作经历 / 云帆网络",
      strength: "strong",
      why: "交易链路的体量与岗位场景直接对应。",
    },
    {
      requirement_id: "n1",
      requirement: "有可观测性平台建设经验。",
      resume_quote: "统一 12 个核心服务的指标与告警，故障定位时间从 30 分钟降到 5 分钟。",
      resume_section: "项目 / 订单可观测平台",
      strength: "partial",
      why: "平台建设有结果，但覆盖范围可以再说明。",
    },
  ],
  gaps: [
    {
      id: "g1",
      requirement: "熟悉 Kubernetes 与云原生部署。",
      severity: "important",
      why_it_matters: "团队用 Kubernetes 部署核心服务，面试会追问生产排障。",
      interview_risk: "面试官可能追问集群排障、滚动发布与回滚流程。",
      ask_user: "你实际处理过哪些 Kubernetes 生产问题？",
      suggested_supplement_hint: "只写真实做过的部分；没有就留空。",
    },
    {
      id: "g2",
      requirement: "推动跨团队的技术方案落地。",
      severity: "important",
      why_it_matters: "高级岗位需要协调多个团队，简历里只有个人主导的项目。",
      interview_risk: "可能会问如何对齐目标、处理分歧与推动上线。",
      ask_user: "有没有一次跨团队协作、由你推动落地的经历？",
      suggested_supplement_hint: "写清协作方、你的角色和最终结果。",
    },
    {
      id: "g3",
      requirement: "有技术博客或公开分享。",
      severity: "nice",
      why_it_matters: "公开输出能增加差异化，但不是硬性要求。",
      interview_risk: "可能会聊最近写过的主题与读者反馈。",
      ask_user: "你的技术博客主要写什么方向？",
      suggested_supplement_hint: "可以补充主题、篇数与阅读量。",
    },
  ],
};

const OPTIMIZED: OptimizedResume = {
  version: 2,
  resume: {
    ...RESUME,
    summary:
      "6 年后端开发经验，专注交易与订单系统；主导订单服务重构，P99 延迟从 420ms 降到 180ms，QPS 提升 45%。",
    experience: [
      {
        ...RESUME.experience[0],
        bullets: [
          "主导订单服务重构，P99 延迟从 420ms 降到 180ms，QPS 提升 45%。",
          "搭建 Kubernetes 发布流水线，把上线时间从 40 分钟缩短到 8 分钟。",
          "设计对账自动化方案，每月节省约 20 小时人工。",
          "牵头订单、支付、风控三个团队对齐指标口径，完成灰度发布。",
        ],
      },
      RESUME.experience[1],
    ],
  },
  change_log: [
    {
      section: "概要",
      before: "6 年后端开发经验，专注交易与订单系统，主导过日订单量 300 万的服务重构。",
      after:
        "6 年后端开发经验，专注交易与订单系统；主导订单服务重构，P99 延迟从 420ms 降到 180ms，QPS 提升 45%。",
      reason: "把已有的量化结果前置，便于招聘官快速看到证据。",
      type: "rewrite",
    },
    {
      section: "工作经历 / 星野科技",
      before: "（未提及跨团队协作）",
      after: "牵头订单、支付、风控三个团队对齐指标口径，完成灰度发布。",
      reason: "使用你确认为真的补充，覆盖 JD 的跨团队要求。",
      type: "add_from_user",
    },
    {
      section: "技能",
      before: "基础设施：Kubernetes · Prometheus · Docker",
      after: "基础设施：Kubernetes（发布流水线）· Prometheus · Docker",
      reason: "让 Kubernetes 的关键词与具体动作关联，便于 ATS 与面试官定位。",
      type: "keyword",
    },
  ],
  notes: [],
};

const FACT_CHECK: FactCheckReport = {
  claims: [
    {
      claim: "主导订单服务重构，P99 延迟从 420ms 降到 180ms，QPS 提升 45%。",
      section: "工作经历 / 星野科技",
      status: "supported",
      evidence: "与原简历「工作经历」中的表述一致。",
      note: "",
    },
    {
      claim: "搭建 Kubernetes 发布流水线，把上线时间从 40 分钟缩短到 8 分钟。",
      section: "工作经历 / 星野科技",
      status: "supported",
      evidence: "与原简历「工作经历」中的表述一致。",
      note: "",
    },
    {
      claim: "牵头订单、支付、风控三个团队对齐指标口径，完成灰度发布。",
      section: "工作经历 / 星野科技",
      status: "supported",
      evidence: "来自你确认过的补充内容。",
      note: "",
    },
    {
      claim: "具备跨团队推动复杂项目落地的经验。",
      section: "概要",
      status: "derived",
      evidence: "由订单服务重构与灰度发布两项经历概括而来。",
      note: "没有新增具体事实。",
    },
    {
      claim: "订单系统支撑日均 500 万笔交易。",
      section: "概要",
      status: "unsupported",
      evidence: "",
      note: "原文只写了「日均处理 120 万笔交易」，500 万没有出处。",
    },
  ],
  summary: { supported: 3, derived: 1, unsupported: 1 },
  repaired: true,
  acknowledged_at: FIXED_TIME,
};

const INTERVIEW: InterviewPrep = {
  priority_gaps: [
    {
      area: "Kubernetes 生产排障",
      why: "JD 明确要求云原生部署，简历只有发布流水线，缺少排障细节。",
      how: "整理一次真实的滚动发布或回滚过程，讲清定位路径、你的动作与结果。",
    },
    {
      area: "跨团队推动",
      why: "高级岗位需要协调多个团队，现有证据集中在一个项目。",
      how: "补一个对齐目标、处理分歧并推动上线的完整案例。",
    },
  ],
  likely_questions: [
    {
      question: "请介绍一次你主导的高并发优化。",
      why_asked: "岗位核心是订单链路的性能与稳定性。",
      how_to_answer:
        "用 STAR 结构讲清背景、瓶颈定位、具体改动与量化结果，重点说明取舍。",
      evidence_to_prepare: ["P99 延迟 420ms → 180ms", "QPS 提升 45%"],
    },
    {
      question: "Kubernetes 发布失败时，你怎么排查和回滚？",
      why_asked: "团队每天都有发布，面试官想确认真实操作经验。",
      how_to_answer: "按「发现 → 定位 → 止损 → 复盘」讲一次真实经历。",
      evidence_to_prepare: ["发布流水线从 40 分钟缩短到 8 分钟"],
    },
    {
      question: "跨团队目标不一致时，你如何推动决策？",
      why_asked: "高级工程师需要影响多个团队。",
      how_to_answer: "说明你如何定义共同指标、拆解分歧并设置验证节点。",
      evidence_to_prepare: ["订单、支付、风控三团队对齐指标口径"],
    },
  ],
  capability_plan: [
    {
      area: "容器化与可观测性",
      why: "团队使用 Kubernetes 与 Prometheus，需要补齐生产实践。",
      how_to_build: "在测试集群完成一次滚动发布、回滚与告警演练，并记录过程。",
      timeframe: "2–3 周",
    },
    {
      area: "技术表达",
      why: "高级岗位需要把复杂问题讲清楚，公开输出也能增加差异化。",
      how_to_build: "把一次订单重构整理成复盘文章，重点写取舍与指标。",
      timeframe: "1 个月",
    },
  ],
};

const RESUME_FILE: ResumeFile = {
  json: RESUME,
  parse_status: "ok",
  original_filename: "林知远-后端工程师.pdf",
};
const JD_FILE: JdFile = {
  json: JD,
  raw_text:
    "招高级后端工程师，负责订单核心链路的研发与稳定性治理；要求熟练使用 Python 或 Go，有高并发交易系统经验，熟悉 Kubernetes 与云原生部署。",
};

function detail(
  id: string,
  title: string,
  status: SessionDetail["status"],
  patch: Partial<SessionDetail> = {},
): SessionDetail {
  return {
    id,
    title,
    status,
    input_revision: 4,
    created_at: FIXED_TIME,
    updated_at: FIXED_TIME,
    resume: RESUME_FILE,
    jd: JD_FILE,
    context: null,
    report: null,
    supplements: [],
    optimized: null,
    fact_check: null,
    interview_prep: null,
    ...patch,
  };
}

const DETAILS: Record<string, SessionDetail> = {
  [REPORT_ID]: detail(REPORT_ID, "高级后端工程师 · 青屿电商", "analyzed", {
    report: REPORT,
  }),
  [FINAL_ID]: detail(FINAL_ID, "高级后端工程师 · 青屿电商", "checked", {
    report: REPORT,
    optimized: OPTIMIZED,
    fact_check: FACT_CHECK,
  }),
  [INTERVIEW_ID]: detail(INTERVIEW_ID, "高级后端工程师 · 青屿电商", "prepped", {
    report: REPORT,
    optimized: OPTIMIZED,
    fact_check: FACT_CHECK,
    interview_prep: INTERVIEW,
  }),
};

const SUMMARIES: SessionSummary[] = [
  {
    id: REPORT_ID,
    title: "高级后端工程师 · 青屿电商",
    status: "analyzed",
    input_revision: 4,
    created_at: FIXED_TIME,
    updated_at: "2026-12-02T09:30:00+00:00",
  },
  {
    id: FINAL_ID,
    title: "数据平台工程师 · 北辰数据",
    status: "checked",
    input_revision: 6,
    created_at: FIXED_TIME,
    updated_at: "2026-12-01T16:20:00+00:00",
  },
  {
    id: HISTORY_ID,
    title: "平台后端工程师 · 云帆网络",
    status: "resume_ready",
    input_revision: 1,
    created_at: FIXED_TIME,
    updated_at: "2026-11-29T11:05:00+00:00",
  },
  {
    id: "c4b7a2e8-5d19-4f62-8a3c-7e0b1d9f2a46",
    title: "风控算法工程师 · 星野科技",
    status: "analyzed",
    input_revision: 3,
    created_at: FIXED_TIME,
    updated_at: "2026-11-27T18:40:00+00:00",
  },
  {
    id: "e8d1f6a3-9c24-4b70-b5e8-3a6f2d1c9e07",
    title: "支付系统工程师 · 云帆网络",
    status: "prepped",
    input_revision: 5,
    created_at: FIXED_TIME,
    updated_at: "2026-11-24T10:15:00+00:00",
  },
];

const SETTINGS: LlmSettings = {
  base_url: "https://api.deepseek.com",
  model: "deepseek-chat",
  temperature: 0.2,
  api_key_set: true,
  api_key_masked: "sk-••••••••••••3f9a",
};

function fulfillJson(route: Route, body: unknown): Promise<void> {
  return route.fulfill({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify(body),
  });
}

async function installMocks(page: Page): Promise<void> {
  await page.route("**/*", async (route) => {
    const url = route.request().url();
    if (!url.includes("/api/") || url.includes("/src/api/")) {
      await route.fallback();
      return;
    }
    const method = route.request().method();
    const pathname = new URL(url).pathname;

    if (pathname === "/api/sessions" && method === "GET") {
      return fulfillJson(route, SUMMARIES);
    }
    if (pathname === "/api/settings/llm" && method === "GET") {
      return fulfillJson(route, SETTINGS);
    }

    const match = /^\/api\/sessions\/([^/]+)(?:\/(.+))?\/?$/.exec(pathname);
    if (match) {
      const id = decodeURIComponent(match[1]);
      const action = match[2] ?? "";
      const session = DETAILS[id];
      if (session && action === "" && method === "GET") {
        return fulfillJson(route, session);
      }
      if (session && action === "report" && method === "GET") {
        return fulfillJson(route, REPORT);
      }
    }

    return route.fulfill({
      status: 500,
      contentType: "application/json",
      body: JSON.stringify({
        error: { code: "unmocked", message: `未模拟的请求：${method} ${pathname}` },
      }),
    });
  });
}

async function capture(
  page: Page,
  url: string,
  readyText: string,
  filename: string,
): Promise<void> {
  await page.goto(url);
  await expect(page.getByText(readyText, { exact: false }).first()).toBeVisible();
  await page.waitForTimeout(350);
  await page.screenshot({
    path: path.join(OUT_DIR, filename),
    animations: "disabled",
  });
}

test.describe("README screenshots", () => {
  test.skip(
    process.env.CAPTURE !== "1",
    "set CAPTURE=1 to regenerate docs/screenshots",
  );

  test("capture the product tour", async ({ page, browser }) => {
    fs.mkdirSync(OUT_DIR, { recursive: true });
    await installMocks(page);

    await page.setViewportSize({ width: 1440, height: 900 });
    await capture(page, "/", "分析记录", "home.png");
    await capture(
      page,
      `/sessions/${REPORT_ID}/report`,
      "过筛概率",
      "report.png",
    );
    await capture(page, `/sessions/${FINAL_ID}/final`, "事实核对", "final.png");
    await capture(
      page,
      `/sessions/${INTERVIEW_ID}/interview`,
      "优先补强的能力",
      "interview.png",
    );
    await capture(page, "/settings", "接口地址", "settings.png");

    const mobile = await browser.newContext({
      viewport: { width: 390, height: 844 },
      deviceScaleFactor: 2,
      isMobile: true,
    });
    const mobilePage = await mobile.newPage();
    await installMocks(mobilePage);
    await capture(
      mobilePage,
      `/sessions/${REPORT_ID}/report`,
      "过筛概率",
      "mobile-report.png",
    );
    await mobile.close();
  });
});
