import styles from "./Output.module.css";

const PRIORITY_COLOR = { "Must Have": "#ef4444", "Should Have": "#f59e0b", "Nice to Have": "#10b981" };

export default function MvpOutput({ data }) {
  if (!data) return null;
  const {
    core_features_v1 = [],
    nice_to_have_v2 = [],
    tech_stack,
    timeline = [],
    team_roles = [],
    success_metrics = [],
    risks = [],
  } = data;

  return (
    <div className={styles.root}>
      {/* Core features */}
      <div className={styles.section}>
        <span className={styles.sectionLabel}>V1 Core Features ({core_features_v1.length})</span>
        <div className={styles.featureGrid}>
          {core_features_v1.map((f, i) => (
            <div key={i} className={styles.featureCard}>
              <div className={styles.featureHeader}>
                <span className={styles.featureName}>{f.feature}</span>
                <span
                  className={styles.priorityBadge}
                  style={{ color: PRIORITY_COLOR[f.priority] || "#2563eb", borderColor: (PRIORITY_COLOR[f.priority] || "#2563eb") + "40", background: (PRIORITY_COLOR[f.priority] || "#2563eb") + "15" }}
                >
                  {f.priority}
                </span>
              </div>
              <p className={styles.featureDesc}>{f.description}</p>
              <p className={styles.featureRationale}>💡 {f.rationale}</p>
            </div>
          ))}
        </div>
      </div>

      {/* V2 features */}
      {nice_to_have_v2.length > 0 && (
        <div className={styles.section}>
          <span className={styles.sectionLabel}>V2 Roadmap</span>
          <div className={styles.v2Grid}>
            {nice_to_have_v2.map((f, i) => (
              <div key={i} className={styles.v2Card}>
                <span className={styles.v2Name}>{f.feature}</span>
                <p className={styles.v2Desc}>{f.description}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tech stack */}
      {tech_stack && (
        <div className={styles.section}>
          <span className={styles.sectionLabel}>Recommended Tech Stack</span>
          <div className={styles.techGrid}>
            {Object.entries(tech_stack).map(([layer, val]) => (
              <div key={layer} className={styles.techCard}>
                <span className={styles.techLayer}>{layer.replace("_", " ").toUpperCase()}</span>
                <span className={styles.techName}>{val?.technology}</span>
                <p className={styles.techReason}>{val?.reason}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Timeline */}
      {timeline.length > 0 && (
        <div className={styles.section}>
          <span className={styles.sectionLabel}>12-Week Timeline</span>
          <div className={styles.timeline}>
            {timeline.map((t, i) => (
              <div key={i} className={styles.timelineItem}>
                <div className={styles.timelineDot} />
                {i < timeline.length - 1 && <div className={styles.timelineLine} />}
                <div className={styles.timelineContent}>
                  <div className={styles.timelineHeader}>
                    <span className={styles.timelineWeek}>{t.week}</span>
                    <span className={styles.timelineMilestone}>{t.milestone}</span>
                  </div>
                  <ul className={styles.timelineDeliverables}>
                    {(t.deliverables || []).map((d, j) => <li key={j}>{d}</li>)}
                  </ul>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className={styles.grid2}>
        {/* Team roles */}
        {team_roles.length > 0 && (
          <div className={styles.section}>
            <span className={styles.sectionLabel}>Team Roles</span>
            {team_roles.map((r, i) => (
              <div key={i} className={styles.roleCard}>
                <div className={styles.roleHeader}>
                  <span className={styles.roleName}>{r.role}</span>
                  <span className={styles.roleType}>{r.type}</span>
                </div>
                <ul className={styles.smallList}>
                  {(r.responsibilities || []).map((resp, j) => <li key={j}>{resp}</li>)}
                </ul>
              </div>
            ))}
          </div>
        )}

        {/* Risks */}
        {risks.length > 0 && (
          <div className={styles.section}>
            <span className={styles.sectionLabel}>Risks & Mitigations</span>
            {risks.map((r, i) => {
              const colors = { High: "#ef4444", Medium: "#f59e0b", Low: "#10b981" };
              const c = colors[r.probability] || "#2563eb";
              return (
                <div key={i} className={styles.riskCard}>
                  <div className={styles.riskHeader}>
                    <span className={styles.riskText}>{r.risk}</span>
                    <span className={styles.impactBadge} style={{ color: c, borderColor: c + "40", background: c + "15" }}>{r.probability}</span>
                  </div>
                  <p className={styles.riskMitigation}>🛡 {r.mitigation}</p>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Success metrics */}
      {success_metrics.length > 0 && (
        <div className={styles.section}>
          <span className={styles.sectionLabel}>Success Metrics</span>
          <div className={styles.metricsRow}>
            {success_metrics.map((m, i) => (
              <div key={i} className={styles.successMetricCard}>
                <span className={styles.smMetric}>{m.metric}</span>
                <span className={styles.smTarget}>{m.target}</span>
                <span className={styles.smMeasure}>{m.measurement}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
