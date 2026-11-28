import styles from "./Output.module.css";

export default function CompetitorOutput({ data }) {
  if (!data) return null;
  const { competitors = [], competitive_gap, positioning_recommendation, competitive_matrix } = data;

  return (
    <div className={styles.root}>
      {/* Positioning recommendation */}
      {positioning_recommendation && (
        <div className={styles.summaryBox} style={{ borderLeftColor: "#16a34a" }}>
          <div className={styles.posHeader}>
            <span className={styles.sectionLabel}>Recommended Positioning</span>
            <span className={styles.strategyBadge}>{positioning_recommendation.strategy}</span>
          </div>
          <p className={styles.summaryText}>{positioning_recommendation.rationale}</p>
          {positioning_recommendation.key_differentiators?.length > 0 && (
            <div className={styles.diffTags}>
              {positioning_recommendation.key_differentiators.map((d, i) => (
                <span key={i} className={styles.diffTag}>{d}</span>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Competitive gap */}
      {competitive_gap && (
        <div className={styles.summaryBox} style={{ borderLeftColor: "#10b981" }}>
          <span className={styles.sectionLabel}>Market Gap</span>
          <p className={styles.summaryText}>{competitive_gap.description}</p>
          {competitive_gap.gap_areas?.length > 0 && (
            <ul className={styles.dotList} style={{ marginTop: "10px" }}>
              {competitive_gap.gap_areas.map((g, i) => <li key={i}>{g}</li>)}
            </ul>
          )}
        </div>
      )}

      {/* Competitor cards */}
      {competitors.length > 0 && (
        <div className={styles.section}>
          <span className={styles.sectionLabel}>Competitor Landscape ({competitors.length})</span>
          <div className={styles.competitorGrid}>
            {competitors.map((c, i) => (
              <div key={i} className={styles.competitorCard}>
                <div className={styles.compHeader}>
                  <div className={styles.compAvatar}>{c.name?.charAt(0)}</div>
                  <div>
                    <span className={styles.compName}>{c.name}</span>
                    <span className={styles.compMeta}>{c.website} · Est. {c.founded}</span>
                  </div>
                  <span className={styles.fundingBadge}>{c.funding}</span>
                </div>
                <div className={styles.compPricing}>
                  <span className={styles.miniLabel}>Pricing</span>
                  <span className={styles.pricingVal}>{c.pricing}</span>
                </div>
                <div className={styles.swotRow}>
                  <div>
                    <span className={styles.miniLabel} style={{ color: "#10b981" }}>Strengths</span>
                    <ul className={styles.smallList}>
                      {(c.strengths || []).map((s, j) => <li key={j}>{s}</li>)}
                    </ul>
                  </div>
                  <div>
                    <span className={styles.miniLabel} style={{ color: "#ef4444" }}>Weaknesses</span>
                    <ul className={styles.smallList}>
                      {(c.weaknesses || []).map((w, j) => <li key={j}>{w}</li>)}
                    </ul>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Competitive matrix score bars */}
      {competitive_matrix && (
        <div className={styles.section}>
          <span className={styles.sectionLabel}>Competitive Scoring</span>
          <div className={styles.matrixGrid}>
            {(competitive_matrix.dimensions || []).map((dim, i) => {
              const ours = competitive_matrix.our_scores?.[i] ?? 0;
              const avg  = competitive_matrix.avg_competitor_scores?.[i] ?? 0;
              return (
                <div key={i} className={styles.matrixRow}>
                  <span className={styles.matrixDim}>{dim}</span>
                  <div className={styles.barGroup}>
                    <div className={styles.barWrap}>
                      <div className={styles.barFill} style={{ width: `${ours * 10}%`, background: "#16a34a" }} />
                    </div>
                    <span className={styles.barScore} style={{ color: "#16a34a" }}>{ours}/10</span>
                  </div>
                  <div className={styles.barGroup}>
                    <div className={styles.barWrap}>
                      <div className={styles.barFill} style={{ width: `${avg * 10}%`, background: "#6b7280" }} />
                    </div>
                    <span className={styles.barScore} style={{ color: "#6b7280" }}>{avg}/10</span>
                  </div>
                </div>
              );
            })}
            <div className={styles.matrixLegend}>
              <span><span className={styles.legendDot} style={{ background: "#16a34a" }} />Us</span>
              <span><span className={styles.legendDot} style={{ background: "#6b7280" }} />Avg Competitor</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
