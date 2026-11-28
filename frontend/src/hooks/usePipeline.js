import { useState, useCallback, useRef } from "react";
import { api } from "../lib/api";

const INITIAL_AGENT_STATES = {
  market_research: "pending",
  competitor:      "pending",
  revenue_model:   "pending",
  mvp_plan:        "pending",
  synthesis:       "pending",
  pitch_deck:      "pending",
};

export function usePipeline() {
  const [status, setStatus]           = useState("idle"); // idle | running | done | error
  const [agentStates, setAgentStates] = useState(INITIAL_AGENT_STATES);
  const [currentAgent, setCurrentAgent] = useState(null);
  const [agentOutputs, setAgentOutputs] = useState({});
  const [runId, setRunId]             = useState(null);
  const [error, setError]             = useState(null);
  const readerRef                     = useRef(null);

  const reset = useCallback(() => {
    setStatus("idle");
    setAgentStates(INITIAL_AGENT_STATES);
    setCurrentAgent(null);
    setAgentOutputs({});
    setRunId(null);
    setError(null);
  }, []);

  const runPipeline = useCallback(async (domain, selectedIdea) => {
    reset();
    setStatus("running");

    try {
      // Step 1: enqueue the job, get run_id back
      const { run_id } = await api.runPipeline(domain, selectedIdea);

      // Step 2: open SSE stream for that run_id
      const response = await api.streamPipeline(run_id);
      if (!response.ok) {
        const err = await response.json().catch(() => ({ detail: "Stream error" }));
        throw new Error(err.detail || "Failed to connect to pipeline stream");
      }

      const reader = response.body.getReader();
      readerRef.current = reader;
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const parts = buffer.split("\n\n");
        buffer = parts.pop(); // keep incomplete chunk

        for (const part of parts) {
          if (!part.trim()) continue;

          // Parse SSE
          const lines = part.split("\n");
          let eventType = "";
          let dataStr   = "";
          for (const line of lines) {
            if (line.startsWith("event: ")) eventType = line.slice(7).trim();
            if (line.startsWith("data: "))  dataStr   = line.slice(6).trim();
          }

          if (!dataStr) continue;

          let payload;
          try { payload = JSON.parse(dataStr); }
          catch { continue; }

          switch (eventType) {
            case "agent_start":
              setCurrentAgent(payload.agent);
              setAgentStates((prev) => ({ ...prev, [payload.agent]: "running" }));
              break;

            case "agent_done":
              setCurrentAgent(null);
              setAgentStates((prev) => ({ ...prev, [payload.agent]: "done" }));
              setAgentOutputs((prev) => ({ ...prev, [payload.agent]: payload.output }));
              break;

            case "agent_error":
              setAgentStates((prev) => ({ ...prev, [payload.agent]: "error" }));
              setAgentOutputs((prev) => ({ ...prev, [payload.agent]: { error: payload.error } }));
              break;

            case "pipeline_done":
              setRunId(payload.run_id);
              setCurrentAgent(null);
              setStatus("done");
              break;

            default:
              break;
          }
        }
      }
    } catch (err) {
      if (err.name !== "AbortError") {
        setError(err.message);
        setStatus("error");
      }
    }
  }, [reset]);

  const cancelPipeline = useCallback(() => {
    if (readerRef.current) {
      readerRef.current.cancel();
      readerRef.current = null;
    }
    setStatus("idle");
  }, []);

  const regenerateAgent = useCallback(async (agentKey, context) => {
    if (!runId) return;
    setAgentStates((prev) => ({ ...prev, [agentKey]: "running" }));
    try {
      const result = await api.regenerateAgent(agentKey, runId, context);
      setAgentOutputs((prev) => ({ ...prev, [agentKey]: result.output }));
      setAgentStates((prev) => ({ ...prev, [agentKey]: "done" }));
    } catch (err) {
      setAgentStates((prev) => ({ ...prev, [agentKey]: "error" }));
      throw err;
    }
  }, [runId]);

  return {
    status,
    agentStates,
    currentAgent,
    agentOutputs,
    runId,
    error,
    runPipeline,
    cancelPipeline,
    regenerateAgent,
    reset,
  };
}
