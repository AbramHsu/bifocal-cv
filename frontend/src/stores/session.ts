import { defineStore } from "pinia";
import { ref } from "vue";

import { request } from "../api/client";
import type {
  JdAnalysis,
  LlmSettings,
  MatchReport,
  SessionDetail,
  SessionSummary,
  SettingsPayload,
  SupplementIn,
  TestConnectionResult,
} from "../api/types";

function toSummary(detail: SessionDetail): SessionSummary {
  return {
    id: detail.id,
    title: detail.title,
    status: detail.status,
    input_revision: detail.input_revision,
    created_at: detail.created_at,
    updated_at: detail.updated_at,
  };
}

export const useSessionStore = defineStore("session", () => {
  const sessions = ref<SessionSummary[]>([]);
  const current = ref<SessionDetail | null>(null);
  const settings = ref<LlmSettings | null>(null);
  const loading = ref(false);

  async function withLoading<T>(task: () => Promise<T>): Promise<T> {
    loading.value = true;
    try {
      return await task();
    } finally {
      loading.value = false;
    }
  }

  function remember(detail: SessionDetail): void {
    current.value = detail;
    sessions.value = [
      toSummary(detail),
      ...sessions.value.filter((item) => item.id !== detail.id),
    ];
  }

  async function fetchSessions(): Promise<void> {
    await withLoading(async () => {
      sessions.value = await request<SessionSummary[]>("/api/sessions");
    });
  }

  async function fetchSession(id: string): Promise<SessionDetail> {
    return withLoading(async () => {
      const detail = await request<SessionDetail>(
        `/api/sessions/${encodeURIComponent(id)}`,
      );
      remember(detail);
      return detail;
    });
  }

  async function sessionAction(
    id: string,
    path: string,
    init?: RequestInit,
  ): Promise<SessionDetail> {
    return withLoading(async () => {
      const detail = await request<SessionDetail>(
        `/api/sessions/${encodeURIComponent(id)}${path}`,
        init,
      );
      remember(detail);
      return detail;
    });
  }

  async function uploadResume(id: string, file: File): Promise<SessionDetail> {
    const form = new FormData();
    form.append("file", file);
    // No manual Content-Type: the browser must add the multipart boundary.
    return sessionAction(id, "/resume", { method: "POST", body: form });
  }

  async function pasteResume(id: string, text: string): Promise<SessionDetail> {
    return sessionAction(id, "/resume-text", {
      method: "POST",
      body: JSON.stringify({ text }),
    });
  }

  async function analyzeJd(id: string, text: string): Promise<SessionDetail> {
    return sessionAction(id, "/jd", {
      method: "POST",
      body: JSON.stringify({ text }),
    });
  }

  async function updateJd(id: string, jd: JdAnalysis): Promise<SessionDetail> {
    return sessionAction(id, "/jd", {
      method: "PUT",
      body: JSON.stringify(jd),
    });
  }

  async function saveContext(id: string, text: string): Promise<SessionDetail> {
    return sessionAction(id, "/context", {
      method: "POST",
      body: JSON.stringify({ text }),
    });
  }

  async function analyze(id: string): Promise<SessionDetail> {
    return sessionAction(id, "/analyze", { method: "POST" });
  }

  async function fetchReport(id: string): Promise<MatchReport> {
    return request<MatchReport>(
      `/api/sessions/${encodeURIComponent(id)}/report`,
    );
  }

  async function saveSupplements(
    id: string,
    items: SupplementIn[],
  ): Promise<SessionDetail> {
    return sessionAction(id, "/supplements", {
      method: "POST",
      body: JSON.stringify({ items }),
    });
  }

  async function rewrite(id: string): Promise<SessionDetail> {
    return sessionAction(id, "/rewrite", { method: "POST" });
  }

  async function patchOptimized(
    id: string,
    path: (string | number)[],
    value: string | null,
  ): Promise<SessionDetail> {
    return sessionAction(id, "/optimized", {
      method: "PATCH",
      body: JSON.stringify({ path, value }),
    });
  }

  async function factCheck(id: string): Promise<SessionDetail> {
    return sessionAction(id, "/fact-check", { method: "POST" });
  }

  async function acknowledgeFactCheck(id: string): Promise<SessionDetail> {
    return withLoading(async () => {
      // Acknowledgment is a 204 with no body; refetch so every derived field
      // (acknowledged_at included) comes from the server, not a local guess.
      await request<void>(
        `/api/sessions/${encodeURIComponent(id)}/fact-check/acknowledge`,
        { method: "POST" },
      );
      const detail = await request<SessionDetail>(
        `/api/sessions/${encodeURIComponent(id)}`,
      );
      remember(detail);
      return detail;
    });
  }

  async function interviewPrep(id: string): Promise<SessionDetail> {
    return sessionAction(id, "/interview-prep", { method: "POST" });
  }

  async function createSession(title = ""): Promise<SessionDetail> {
    return withLoading(async () => {
      const detail = await request<SessionDetail>("/api/sessions", {
        method: "POST",
        body: JSON.stringify({ title }),
      });
      remember(detail);
      return detail;
    });
  }

  async function deleteSession(id: string): Promise<void> {
    await withLoading(async () => {
      await request<void>(`/api/sessions/${encodeURIComponent(id)}`, {
        method: "DELETE",
      });
      sessions.value = sessions.value.filter((item) => item.id !== id);
      if (current.value?.id === id) {
        current.value = null;
      }
    });
  }

  async function clearAll(): Promise<void> {
    await withLoading(async () => {
      await request<void>("/api/sessions", { method: "DELETE" });
      sessions.value = [];
      current.value = null;
    });
  }

  async function fetchSettings(): Promise<LlmSettings> {
    return withLoading(async () => {
      const loaded = await request<LlmSettings>("/api/settings/llm");
      settings.value = loaded;
      return loaded;
    });
  }

  async function saveSettings(payload: SettingsPayload): Promise<LlmSettings> {
    return withLoading(async () => {
      const saved = await request<LlmSettings>("/api/settings/llm", {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      settings.value = saved;
      return saved;
    });
  }

  async function testConnection(): Promise<TestConnectionResult> {
    return withLoading(() =>
      request<TestConnectionResult>("/api/settings/llm/test", { method: "POST" }),
    );
  }

  return {
    sessions,
    current,
    settings,
    loading,
    fetchSessions,
    fetchSession,
    uploadResume,
    pasteResume,
    analyzeJd,
    updateJd,
    saveContext,
    analyze,
    fetchReport,
    saveSupplements,
    rewrite,
    patchOptimized,
    factCheck,
    acknowledgeFactCheck,
    interviewPrep,
    createSession,
    deleteSession,
    clearAll,
    fetchSettings,
    saveSettings,
    testConnection,
  };
});
