import styles from "./Output.module.css";

const IMPACT_COLOR = { High: "#ef4444", Medium: "#f59e0b", Low: "#10b981" };

export default function MarketOutput({ data }) {
  if (!data) return null;
  const { tam, sam, som, market_trends = [], customer_persona, pain_points = [], opportunity_summary } = data;

  return (
    <div className={styles.root}>
      {/* TAM / SAM / SOM */}
      <div className={styles.metricsRow}>
        {[
          { label: "TAM", obj: tam, color: "#7C3AED" },
          { label: "SAM", obj: sam, color: "#8B5CF6" },
          { label: "SOM", obj: som, color: "#10b981" },
        ].map(({ label, obj, color }) => (
          <div key={label} className={styles.metricCard} style={{ borderTopColor: color }}>
            <span className={styles.metricLabel}>{label}</span>
            <span className={styles.metricValue} style={{ color }}>{obj?.value || "—"}</span>
            <p className={styles.metricDesc}>{obj?.description || ""}</p>
          </div>
        ))}
      </div>

      {/* Opportunity summary */}
      {opportunity_summary && (
        <div className={styles.summaryBox}>
          <span className={styles.sectionLabel}>Market Opportunity</span>
          <p className={styles.summaryText}>{opportunity_summary}</p>
        </div>
      )}

      {/* Trends */}
      {market_trends.length > 0 && (
        <div className={styles.section}>
          <span className={styles.sectionLabel}>Market Trends</span>
          <div className={styles.grid2}>
            {market_trends.map((t, i) => (
              <div key={i} className={styles.trendCard}>
                <div className={styles.trendHeader}>
                  <span className={styles.trendName}>{t.trend}</span>
                  <span
                    className={styles.impactBadge}
                    style={{ color: IMPACT_COLOR[t.impact], borderColor: IMPACT_COLOR[t.impact] + "40", background: IMPACT_COLOR[t.impact] + "15" }}
                  >
                    {t.impact}
                  </span>
                </div>
                <p className={styles.trendDesc}>{t.description}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Persona */}
      {customer_persona && (
        <div className={styles.section}>
          <span className={styles.sectionLabel}>Customer Persona — {customer_persona.name}</span>
          <div className={styles.personaGrid}>
            <div className={styles.personaInfo}>
              <div className={styles.personaAvatar}>
                {customer_persona.name?.charAt(0) || "?"}
              </div>
              <div>
                <p className={styles.personaRole}>{customer_persona.role}</p>
                <p className={styles.personaAge}>{customer_persona.age_range}</p>
              </div>
            </div>
            <div className={styles.personaLists}>
              <div>
                <span className={styles.miniLabel}>Goals</span>
                <ul className={styles.dotList}>
                  {(customer_persona.goals || []).map((g, i) => <li key={i}>{g}</li>)}
                </ul>
              </div>
              <div>
                <span className={styles.miniLabel}>Frustrations</span>
                <ul className={styles.dotList} style={{ "--dot-color": "#ef4444" }}>
                  {(customer_persona.frustrations || []).map((f, i) => <li key={i}>{f}</li>)}
                </ul>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Pain Points */}
      {pain_points.length > 0 && (
        <div className={styles.section}>
          <span className={styles.sectionLabel}>Key Pain Points</span>
          <div className={styles.painList}>
            {pain_points.map((p, i) => (
              <div key={i} className={styles.painItem}>
                <div className={styles.painHeader}>
                  <span className={styles.painPoint}>{p.point}</span>
                  <span
                    className={styles.impactBadge}
                    style={{ color: IMPACT_COLOR[p.severity], borderColor: IMPACT_COLOR[p.severity] + "40", background: IMPACT_COLOR[p.severity] + "15" }}
                  >
                    {p.severity}
                  </span>
                </div>
                <p className={styles.painSolution}>Current fix: {p.current_solution}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
