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

function RateBar({ value, color }) {
  const pct = Math.round(value * 10) / 10;
  return (
    <div className={styles.rateBarWrap}>
      <div className={styles.rateBar} style={{ width: `${pct}%`, background: color }} />
      <span className={styles.rateLabel}>{pct}%</span>
    </div>
  );
}

function LatencyBar({ ms, max }) {
  const pct = Math.min((ms / max) * 100, 100);
  const color = ms < 5000 ? "#10b981" : ms < 15000 ? "#f59e0b" : "#ef4444";
  return (
    <div className={styles.rateBarWrap}>
      <div className={styles.rateBar} style={{ width: `${pct}%`, background: color }} />
      <span className={styles.rateLabel}>{(ms / 1000).toFixed(1)}s</span>
    </div>
  );
}

function DailyChart({ data }) {
  if (!data || data.length === 0) return <div className={styles.empty}>No request data yet.</div>;
  const max = Math.max(...data.map(d => d.count), 1);
  return (
    <div className={styles.chartWrap}>
      {data.map(d => (
        <div key={d.date} className={styles.chartCol}>
          <div className={styles.chartBarOuter}>
            <div
              className={styles.chartBar}
              style={{ height: `${Math.round((d.count / max) * 100)}%` }}
              title={`${d.count} requests`}
            />
          </div>
          <div className={styles.chartDate}>{d.date.slice(5)}</div>
          <div className={styles.chartCount}>{d.count}</div>
        </div>
      ))}
    </div>
  );
}

const VIEWS = [
  { label: "All time", value: 0 },
  { label: "Last 10", value: 10 },
  { label: "Last 5", value: 5 },
  { label: "Last 1", value: 1 },
];

export default function EvalsPage() {
  const [metrics, setMetrics] = useState([]);
  const [total, setTotal] = useState(0);
  const [pipelineRuns, setPipelineRuns] = useState(0);
  const [daily, setDaily] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [lastRefresh, setLastRefresh] = useState(null);
  const [view, setView] = useState(0); // 0 = all time

  async function load(recentRuns = view) {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getMetrics(recentRuns);
      setMetrics(data.metrics || []);
      setTotal(data.total_rows || 0);
      setPipelineRuns(data.pipeline_runs || 0);
      setDaily(data.daily_requests || []);
      setLastRefresh(new Date().toLocaleTimeString());
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(view); }, [view]);

  const maxLatency = Math.max(...metrics.map(m => m.avg_latency_ms), 1);
  const overallSuccess = metrics.length
    ? Math.round(metrics.reduce((s, m) => s + m.success_rate, 0) / metrics.length)
    : 0;
  const overallFailure = 100 - overallSuccess;
  const totalErrors = metrics.reduce((s, m) => s + m.error_count, 0);
  const totalTokens = metrics.reduce((s, m) => s + (m.total_tokens || 0), 0);
  const totalCost = metrics.reduce((s, m) => s + (m.total_cost_usd || 0), 0);
  const totalRetries = metrics.reduce((s, m) => s + (m.total_retries || 0), 0);

  return (
    <div className={styles.page}>
      <div className={styles.header}>
        <div>
          <h1 className={styles.title}>Agent Eval Dashboard</h1>
          <p className={styles.subtitle}>
            {total} agent runs · {pipelineRuns} pipeline runs · Last updated {lastRefresh || "—"}
          </p>
        </div>
        <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
          <div style={{ display: "flex", background: "#e8e4f0", borderRadius: "8px", padding: "3px", gap: "2px" }}>
            {VIEWS.map(v => (
              <button
                key={v.value}
                onClick={() => setView(v.value)}
                style={{
                  padding: "0.35rem 0.9rem",
                  borderRadius: "6px",
                  border: "none",
                  cursor: "pointer",
                  fontSize: "0.8rem",
                  fontWeight: view === v.value ? 600 : 400,
                  background: view === v.value ? "#6366f1" : "transparent",
                  color: view === v.value ? "#fff" : "#4b5563",
                  transition: "all 0.15s",
                  whiteSpace: "nowrap",
                }}
              >
                {v.label}
              </button>
            ))}
          </div>
          <button className={styles.refreshBtn} onClick={() => load(view)} disabled={loading}>
            {loading ? "Loading…" : "↻ Refresh"}
          </button>
        </div>
      </div>

      {/* Summary cards */}
      <div className={styles.summaryRow}>
        <div className={styles.card}>
          <div className={styles.cardLabel}>Total Pipeline Runs</div>
          <div className={styles.cardValue}>{pipelineRuns}</div>
        </div>
        <div className={styles.card}>
          <div className={styles.cardLabel}>Success Rate</div>
          <div className={styles.cardValue} style={{ color: overallSuccess >= 80 ? "#10b981" : "#f59e0b" }}>
            {overallSuccess}%
          </div>
        </div>
        <div className={styles.card}>
          <div className={styles.cardLabel}>Failure Rate</div>
          <div className={styles.cardValue} style={{ color: overallFailure <= 20 ? "#10b981" : "#ef4444" }}>
            {overallFailure}%
          </div>
        </div>
        <div className={styles.card}>
          <div className={styles.cardLabel}>Total Errors</div>
          <div className={styles.cardValue} style={{ color: totalErrors === 0 ? "#10b981" : "#ef4444" }}>
            {totalErrors}
          </div>
        </div>
        <div className={styles.card}>
          <div className={styles.cardLabel}>Agent Runs Tracked</div>
          <div className={styles.cardValue}>{total}</div>
        </div>
        <div className={styles.card}>
          <div className={styles.cardLabel}>Total Tokens Used</div>
          <div className={styles.cardValue} style={{ fontSize: "1.1rem" }}>
            {totalTokens >= 1000 ? `${(totalTokens / 1000).toFixed(1)}k` : totalTokens}
          </div>
        </div>
        <div className={styles.card}>
          <div className={styles.cardLabel}>Total Cost</div>
          <div className={styles.cardValue} style={{ fontSize: "1.1rem", color: "#a78bfa" }}>
            ${totalCost.toFixed(4)}
          </div>
        </div>
        <div className={styles.card}>
          <div className={styles.cardLabel}>Total Retries</div>
          <div className={styles.cardValue} style={{ color: totalRetries === 0 ? "#10b981" : "#f59e0b" }}>
            {totalRetries}
          </div>
        </div>
      </div>

      {/* Daily requests chart */}
      <div className={styles.section}>
        <h2 className={styles.sectionTitle}>Requests per Day (last 14 days)</h2>
        <div className={styles.chartBox}>
          <DailyChart data={daily} />
        </div>
      </div>

      {error && <div className={styles.error}>Error: {error}</div>}

      {/* Per-agent table */}
      <div className={styles.section}>
        <h2 className={styles.sectionTitle}>Per-Agent Breakdown</h2>
        {!loading && metrics.length === 0 && !error ? (
          <div className={styles.empty}>No data yet — run a pipeline to start collecting metrics.</div>
        ) : (
          <div className={styles.table}>
            <div className={styles.tableHeader}>
              <span>Agent</span>
              <span>Runs</span>
              <span>Success Rate</span>
              <span>Failure Rate</span>
              <span>Avg Latency</span>
              <span>Tokens</span>
              <span>Cost</span>
              <span>Retries</span>
              <span>Errors</span>
            </div>
            {metrics.map(m => (
              <div key={m.agent} className={styles.tableRow}>
                <span className={styles.agentName}>
                  {AGENT_ICONS[m.agent] || "🤖"} {AGENT_LABELS[m.agent] || m.agent}
                </span>
                <span className={styles.cell}>{m.total_runs}</span>
                <span className={styles.cell}>
                  <RateBar value={m.success_rate} color="#10b981" />
                </span>
                <span className={styles.cell}>
                  <RateBar value={Math.round((100 - m.success_rate) * 10) / 10} color={(100 - m.success_rate) > 20 ? "#ef4444" : "#6b7280"} />
                </span>
                <span className={styles.cell}>
                  <LatencyBar ms={m.avg_latency_ms} max={maxLatency} />
                </span>
                <span className={styles.cell} style={{ fontSize: "0.78rem", color: "#a78bfa" }}>
                  {m.total_tokens >= 1000 ? `${(m.total_tokens / 1000).toFixed(1)}k` : (m.total_tokens || 0)}
                </span>
                <span className={styles.cell} style={{ fontSize: "0.78rem", color: "#a78bfa" }}>
                  ${(m.total_cost_usd || 0).toFixed(4)}
                </span>
                <span className={styles.cell} style={{ color: (m.total_retries || 0) > 0 ? "#f59e0b" : "#6b7280" }}>
                  {m.total_retries || 0}
                </span>
                <span className={styles.cell}>
                  {m.error_count > 0
                    ? <span style={{ color: "#ef4444" }}>{m.error_count} failed</span>
                    : <span style={{ color: "#10b981" }}>✓ clean</span>}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

    </div>
  );
}
