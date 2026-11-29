import { supabase } from "./supabase";

const BASE_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

// Build headers with the current Supabase JWT
async function authHeaders(extra = {}) {
  const {
    data: { session },
  } = await supabase.auth.getSession();
  const token = session?.access_token;
  if (!token) throw new Error("Not authenticated");
  return {
    "Content-Type": "application/json",
    Authorization: `Bearer ${token}`,
    ...extra,
  };
}

export const api = {
  async generateIdeas(domain) {
    const headers = await authHeaders();
    const res = await fetch(`${BASE_URL}/api/generate-ideas`, {
      method: "POST",
      headers,
      body: JSON.stringify({ domain }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Unknown error" }));
      throw new Error(err.detail || "Failed to generate ideas");
    }
    return res.json();
  },

  // Start the pipeline, returns { run_id }
  async runPipeline(domain, selectedIdea, runId = null) {
    const headers = await authHeaders();
    const res = await fetch(`${BASE_URL}/api/run-pipeline`, {
      method: "POST",
      headers,
      body: JSON.stringify({ domain, selected_idea: selectedIdea, run_id: runId }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Pipeline failed to start" }));
      throw new Error(err.detail || "Pipeline failed to start");
    }
    return res.json(); // { run_id, status }
  },

  // Returns a raw SSE Response for streaming pipeline events
  async streamPipeline(runId) {
    const { data: { session } } = await supabase.auth.getSession();
    const token = session?.access_token;
    if (!token) throw new Error("Not authenticated");
    return fetch(`${BASE_URL}/api/pipeline-stream/${runId}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  },

  async regenerateAgent(agentName, runId, context) {
    const headers = await authHeaders();
    const res = await fetch(`${BASE_URL}/api/regenerate`, {
      method: "POST",
      headers,
      body: JSON.stringify({ agent_name: agentName, run_id: runId, context }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Unknown error" }));
      throw new Error(err.detail || "Failed to regenerate");
    }
    return res.json();
  },

  // Download a protected POST endpoint and return a blob object URL
  async downloadFile(endpoint) {
    const headers = await authHeaders();
    const res = await fetch(`${BASE_URL}${endpoint}`, {
      method: "POST",
      headers,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Download failed" }));
      throw new Error(err.detail || "Download failed");
    }
    const blob = await res.blob();
    return URL.createObjectURL(blob);
  },

  getPptxEndpoint(runId) {
    return `/api/generate-pptx/${runId}`;
  },

  getPdfEndpoint(runId) {
    return `/api/generate-pdf/${runId}`;
  },

  async getRuns() {
    const headers = await authHeaders();
    const res = await fetch(`${BASE_URL}/api/runs`, { headers });
    if (!res.ok) throw new Error("Failed to fetch runs");
    return res.json();
  },

  async getRun(runId) {
    const headers = await authHeaders();
    const res = await fetch(`${BASE_URL}/api/runs/${runId}`, { headers });
    if (!res.ok) throw new Error("Run not found");
    return res.json();
  },

  async getMetrics(recentRuns = 0) {
    const headers = await authHeaders();
    const url = recentRuns > 0
      ? `${BASE_URL}/api/metrics?recent_runs=${recentRuns}`
      : `${BASE_URL}/api/metrics`;
    const res = await fetch(url, { headers });
    if (!res.ok) throw new Error("Failed to fetch metrics");
    return res.json();
  },

  async setRunVisibility(runId, isPublic) {
    const headers = await authHeaders();
    const res = await fetch(`${BASE_URL}/api/runs/${runId}/visibility`, {
      method: "PATCH",
      headers,
      body: JSON.stringify({ is_public: isPublic }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Failed to update visibility" }));
      throw new Error(err.detail || "Failed to update visibility");
    }
    return res.json(); // { run_id, is_public, share_url }
  },

  async getPublicRun(runId) {
    const res = await fetch(`${BASE_URL}/api/public/runs/${runId}`);
    if (!res.ok) throw new Error("Run not found or not public");
    return res.json();
  },
};
