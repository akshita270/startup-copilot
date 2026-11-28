import styles from "./Output.module.css";

export default function SynthesisOutput({ data }) {
  if (!data) return null;
  const { executive_summary, one_pager, key_metrics = [], startup_score, next_steps = [] } = data;

  const scoreColor = (v) => {
    if (v >= 80) return "#10b981";
    if (v >= 60) return "#f59e0b";
    return "#ef4444";
  };

  return (
    <div className={styles.root}>
      {/* Executive summary */}
      {executive_summary && (
        <div className={styles.execSummary}>
          <span className={styles.sectionLabel}>Executive Summary</span>
          <p className={styles.execText}>{executive_summary}</p>
        </div>
      )}

      {/* Startup score */}
      {startup_score && (
        <div className={styles.section}>
          <span className={styles.sectionLabel}>Startup Score</span>
          <div className={styles.scoreCard}>
            <div className={styles.overallScore}>
              <span
                className={styles.scoreNumber}
                style={{ color: scoreColor(startup_score.overall) }}
              >
                {startup_score.overall}
              </span>
              <span className={styles.scoreLabel}>/ 100</span>
            </div>
            <div className={styles.scoreDimensions}>
              {[
                { label: "Market Opportunity",  val: startup_score.market_opportunity },
                { label: "Execution Difficulty", val: startup_score.execution_difficulty },
                { label: "Competitive Moat",    val: startup_score.competitive_moat },
                { label: "Revenue Potential",   val: startup_score.revenue_potential },
              ].map(({ label, val }) => (
                <div key={label} className={styles.scoreDim}>
                  <div className={styles.scoreDimHeader}>
                    <span className={styles.scoreDimLabel}>{label}</span>
                    <span className={styles.scoreDimVal} style={{ color: scoreColor(val) }}>{val}</span>
                  </div>
                  <div className={styles.scoreBar}>
                    <div
                      className={styles.scoreBarFill}
                      style={{ width: `${val}%`, background: scoreColor(val) }}
                    />
                  </div>
                </div>
              ))}
            </div>
            {startup_score.commentary && (
              <p className={styles.scoreCommentary}>{startup_score.commentary}</p>
            )}
          </div>
        </div>
      )}

      {/* One pager */}
      {one_pager && (
        <div className={styles.section}>
          <span className={styles.sectionLabel}>One-Pager Brief</span>
          <div className={styles.onePager}>
            <h3 className={styles.onePagerHeadline}>{one_pager.headline}</h3>
            <div className={styles.onePagerGrid}>
              {[
                { label: "The Problem",    text: one_pager.the_problem,    icon: "🔥" },
                { label: "The Solution",   text: one_pager.the_solution,   icon: "✨" },
                { label: "Why Now",        text: one_pager.why_now,        icon: "⚡" },
                { label: "Business Model", text: one_pager.business_model, icon: "💰" },
                { label: "Traction Goal",  text: one_pager.traction_goal,  icon: "🎯" },
                { label: "The Ask",        text: one_pager.ask,            icon: "🤝" },
              ].map(({ label, text, icon }) => (
                <div key={label} className={styles.onePagerCard}>
                  <span className={styles.onePagerIcon}>{icon}</span>
                  <div>
                    <span className={styles.miniLabel}>{label}</span>
                    <p className={styles.onePagerText}>{text}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Key metrics */}
      {key_metrics.length > 0 && (
        <div className={styles.section}>
          <span className={styles.sectionLabel}>Key Metrics</span>
          <div className={styles.metricsRow}>
            {key_metrics.map((m, i) => (
              <div key={i} className={styles.metricCard} style={{ borderTopColor: ["#22c55e", "#22c55e", "#f59e0b", "#0ea5e9"][i % 4] }}>
                <span className={styles.metricValue} style={{ color: ["#22c55e", "#22c55e", "#f59e0b", "#0ea5e9"][i % 4] }}>{m.value}</span>
                <span className={styles.metricLabel}>{m.metric}</span>
                <p className={styles.metricDesc}>{m.context}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Next steps */}
      {next_steps.length > 0 && (
        <div className={styles.section}>
          <span className={styles.sectionLabel}>Next Steps</span>
          <div className={styles.nextSteps}>
            {next_steps.map((s, i) => {
              const prioColors = { Immediate: "#ef4444", "Short-term": "#f59e0b", "Long-term": "#10b981" };
              const c = prioColors[s.priority] || "#16a34a";
              return (
                <div key={i} className={styles.nextStepItem}>
                  <span className={styles.nextStepNum} style={{ background: c + "20", color: c }}>{i + 1}</span>
                  <div className={styles.nextStepBody}>
                    <span className={styles.nextStepText}>{s.step}</span>
                    <div className={styles.nextStepMeta}>
                      <span className={styles.nextStepPrio} style={{ color: c }}>{s.priority}</span>
                      <span className={styles.nextStepOwner}>{s.owner}</span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
