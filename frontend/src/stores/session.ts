import { defineStore } from "pinia";
import { ref } from "vue";

import { request } from "../api/client";
import type {
  LlmSettings,
  SessionDetail,
  SessionSummary,
  SettingsPayload,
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
    createSession,
    deleteSession,
    clearAll,
    fetchSettings,
    saveSettings,
    testConnection,
  };
});
