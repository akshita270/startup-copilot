import { useState } from "react";
import { RefreshCw, ChevronDown, ChevronUp, AlertCircle } from "lucide-react";
import styles from "./AgentOutputCard.module.css";
import MarketOutput from "./outputs/MarketOutput";
import CompetitorOutput from "./outputs/CompetitorOutput";
import RevenueOutput from "./outputs/RevenueOutput";
import MvpOutput from "./outputs/MvpOutput";
import SynthesisOutput from "./outputs/SynthesisOutput";
import PitchOutput from "./outputs/PitchOutput";

const OUTPUT_COMPONENTS = {
  market_research: MarketOutput,
  competitor:      CompetitorOutput,
  revenue_model:   RevenueOutput,
  mvp_plan:        MvpOutput,
  synthesis:       SynthesisOutput,
  pitch_deck:      PitchOutput,
};

const AGENT_META = {
  market_research: { label: "Market Research",     emoji: "📊", color: "#16a34a" },
  competitor:      { label: "Competitor Analysis", emoji: "🎯", color: "#0891b2" },
  revenue_model:   { label: "Revenue Model",       emoji: "💰", color: "#f59e0b" },
  mvp_plan:        { label: "MVP Planner",         emoji: "🚀", color: "#84cc16" },
  synthesis:       { label: "Synthesis Brief",     emoji: "🧠", color: "#a855f7" },
  pitch_deck:      { label: "Pitch Generator",     emoji: "📝", color: "#f97316" },
};

export default function AgentOutputCard({
  agentKey,
  output,
  onRegenerate,
  isRegenerating = false,
}) {
  const [collapsed, setCollapsed] = useState(false);
  const meta = AGENT_META[agentKey] || { label: agentKey, emoji: "🤖", color: "#16a34a" };
  const OutputComponent = OUTPUT_COMPONENTS[agentKey];
  const hasError = output?.error;

  return (
    <div className={styles.card}>
      {/* Header */}
      <div className={styles.header} onClick={() => setCollapsed((c) => !c)}>
        <div className={styles.headerLeft}>
          <span className={styles.emoji}>{meta.emoji}</span>
          <div>
            <h3 className={styles.title}>{meta.label}</h3>
            <div className={styles.dot} style={{ background: meta.color }} />
          </div>
        </div>
        <div className={styles.headerRight}>
          {onRegenerate && (
            <button
              className={styles.regenBtn}
              onClick={(e) => {
                e.stopPropagation();
                onRegenerate(agentKey);
              }}
              disabled={isRegenerating}
              title="Regenerate this section"
            >
              <RefreshCw size={14} className={isRegenerating ? styles.spin : ""} />
              {isRegenerating ? "Regenerating..." : "Regenerate"}
            </button>
          )}
          <button className={styles.toggleBtn}>
            {collapsed ? <ChevronDown size={16} /> : <ChevronUp size={16} />}
          </button>
        </div>
      </div>

      {/* Body */}
      {!collapsed && (
        <div className={styles.body}>
          {hasError ? (
            <div className={styles.errorState}>
              <AlertCircle size={16} />
              <span>Agent error: {output.error}</span>
            </div>
          ) : OutputComponent ? (
            <OutputComponent data={output} />
          ) : (
            <pre className={styles.rawJson}>{JSON.stringify(output, null, 2)}</pre>
          )}
        </div>
      )}
    </div>
  );
}
