import { describe, expect, it, vi, beforeEach } from "vitest";
import { createPinia, setActivePinia } from "pinia";
import { useSessionStore } from "./session";

beforeEach(() => setActivePinia(createPinia()));

describe("session store", () => {
  it("loads session history", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      json: async () => [{ id: "s1", title: "后端", status: "created" }],
    }));
    const store = useSessionStore();
    await store.fetchSessions();
    expect(store.sessions).toHaveLength(1);
    expect(store.sessions[0].id).toBe("s1");
  });

  it("surfaces API error codes", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: false,
      status: 409,
      json: async () => ({ error: { code: "unsupported_claims", message: "有未确认项", issues: [] } }),
    }));
    const store = useSessionStore();
    await expect(store.fetchSession("s1")).rejects.toMatchObject({ code: "unsupported_claims" });
  });
});
