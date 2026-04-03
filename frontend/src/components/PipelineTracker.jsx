import { Check, Loader2, Clock, ChevronRight } from "lucide-react";
import styles from "./PipelineTracker.module.css";

const AGENTS = [
  { key: "market_research", label: "Market Research",     emoji: "📊" },
  { key: "competitor",      label: "Competitor Analysis", emoji: "🎯" },
  { key: "revenue_model",   label: "Revenue Model",       emoji: "💰" },
  { key: "mvp_plan",        label: "MVP Planner",         emoji: "🚀" },
  { key: "synthesis",       label: "Synthesis",           emoji: "🧠" },
  { key: "pitch_deck",      label: "Pitch Generator",     emoji: "📝" },
];

export default function PipelineTracker({ agentStates = {}, currentAgent = null }) {
  return (
    <div className={styles.tracker}>
      <div className={styles.header}>
        <h3 className={styles.title}>AI Pipeline</h3>
        <span className={styles.subtitle}>Multi-agent workflow</span>
      </div>
      <div className={styles.steps}>
        {AGENTS.map((agent, idx) => {
          const state = agentStates[agent.key] || "pending";
          const isActive = currentAgent === agent.key;
          const isDone = state === "done";
          const isError = state === "error";
          const isPending = state === "pending";

          return (
            <div
              key={agent.key}
              className={`${styles.step} ${isActive ? styles.active : ""} ${isDone ? styles.done : ""} ${isError ? styles.error : ""}`}
            >
              {/* Connector line */}
              {idx < AGENTS.length - 1 && (
                <div className={`${styles.connector} ${isDone ? styles.connectorDone : ""}`} />
              )}

              {/* Icon */}
              <div className={styles.iconWrap}>
                {isDone ? (
                  <Check size={14} strokeWidth={3} />
                ) : isActive ? (
                  <Loader2 size={14} className={styles.spin} />
                ) : isError ? (
                  <span style={{ fontSize: "12px" }}>!</span>
                ) : (
                  <Clock size={12} />
                )}
              </div>

              {/* Label */}
              <div className={styles.labelWrap}>
                <span className={styles.emoji}>{agent.emoji}</span>
                <span className={styles.label}>{agent.label}</span>
                {isActive && <span className={styles.runningBadge}>Running</span>}
                {isDone && <span className={styles.doneBadge}>Done</span>}
                {isError && <span className={styles.errorBadge}>Error</span>}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
