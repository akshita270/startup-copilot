import { useEffect, useState } from "react";
import { api } from "../lib/api";
import styles from "./EvalsPage.module.css";

const AGENT_ICONS = {
  market_research: "📊",
  competitor: "🎯",
  revenue_model: "💰",
  mvp_plan: "🚀",
  synthesis: "🧠",
  pitch_deck: "📝",
};

const AGENT_LABELS = {
  market_research: "Market Research",
  competitor: "Competitor Analysis",
  revenue_model: "Revenue Model",
  mvp_plan: "MVP Planner",
  synthesis: "Synthesis",
  pitch_deck: "Pitch Deck",
};

function SuccessBadge({ rate }) {
  const color = rate >= 90 ? "#10b981" : rate >= 70 ? "#f59e0b" : "#ef4444";
  return (
    <span style={{ color, fontWeight: 700, fontSize: "1.1rem" }}>
      {rate}%
    </span>
  );
}

function LatencyBar({ ms, max }) {
  const pct = Math.min((ms / max) * 100, 100);
  const color = ms < 5000 ? "#10b981" : ms < 15000 ? "#f59e0b" : "#ef4444";
  return (
    <div className={styles.barWrap}>
      <div className={styles.bar} style={{ width: `${pct}%`, background: color }} />
      <span className={styles.barLabel}>{(ms / 1000).toFixed(1)}s</span>
    </div>
  );
}

export default function EvalsPage() {
  const [metrics, setMetrics] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [lastRefresh, setLastRefresh] = useState(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getMetrics();
      setMetrics(data.metrics || []);
      setTotal(data.total_rows || 0);
      setLastRefresh(new Date().toLocaleTimeString());
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  const maxLatency = Math.max(...metrics.map(m => m.avg_latency_ms), 1);
  const totalRuns = metrics.reduce((s, m) => s + m.total_runs, 0) / (metrics.length || 1);
  const overallSuccess = metrics.length
    ? Math.round(metrics.reduce((s, m) => s + m.success_rate, 0) / metrics.length)
    : 0;

  return (
    <div className={styles.page}>
      <div className={styles.header}>
        <div>
          <h1 className={styles.title}>Agent Eval Dashboard</h1>
          <p className={styles.subtitle}>
            {total} total runs tracked · Last updated {lastRefresh || "—"}
          </p>
        </div>
        <button className={styles.refreshBtn} onClick={load} disabled={loading}>
          {loading ? "Loading…" : "↻ Refresh"}
        </button>
      </div>

      {/* Summary cards */}
      <div className={styles.summaryRow}>
        <div className={styles.card}>
          <div className={styles.cardLabel}>Overall Success Rate</div>
          <div className={styles.cardValue} style={{ color: overallSuccess >= 80 ? "#10b981" : "#f59e0b" }}>
            {overallSuccess}%
          </div>
        </div>
        <div className={styles.card}>
          <div className={styles.cardLabel}>Total Agent Runs</div>
          <div className={styles.cardValue}>{total}</div>
        </div>
        <div className={styles.card}>
          <div className={styles.cardLabel}>Agents Tracked</div>
          <div className={styles.cardValue}>{metrics.length}</div>
        </div>
        <div className={styles.card}>
          <div className={styles.cardLabel}>Langfuse Tracing</div>
          <div className={styles.cardValue} style={{ color: "#10b981", fontSize: "1rem" }}>Active</div>
        </div>
      </div>

      {error && <div className={styles.error}>Error: {error}</div>}

      {/* Per-agent table */}
      {!loading && metrics.length === 0 && !error && (
        <div className={styles.empty}>
          No data yet — run a pipeline to start collecting metrics.
        </div>
      )}

      {metrics.length > 0 && (
        <div className={styles.table}>
          <div className={styles.tableHeader}>
            <span>Agent</span>
            <span>Runs</span>
            <span>Success Rate</span>
            <span>Avg Latency</span>
            <span>Errors</span>
          </div>
          {metrics.map(m => (
            <div key={m.agent} className={styles.tableRow}>
              <span className={styles.agentName}>
                {AGENT_ICONS[m.agent] || "🤖"} {AGENT_LABELS[m.agent] || m.agent}
              </span>
              <span className={styles.cell}>{m.total_runs}</span>
              <span className={styles.cell}><SuccessBadge rate={m.success_rate} /></span>
              <span className={styles.cell}>
                <LatencyBar ms={m.avg_latency_ms} max={maxLatency} />
              </span>
              <span className={styles.cell}>
                {m.error_count > 0 ? (
                  <span style={{ color: "#ef4444" }}>{m.error_count} failed</span>
                ) : (
                  <span style={{ color: "#10b981" }}>✓ clean</span>
                )}
              </span>
            </div>
          ))}
        </div>
      )}

      <div className={styles.footer}>
        LLM quality traces available in{" "}
        <a href="https://cloud.langfuse.com" target="_blank" rel="noreferrer" className={styles.link}>
          Langfuse Cloud →
        </a>
      </div>
    </div>
  );
}
