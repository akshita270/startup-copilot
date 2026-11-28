import styles from "./Output.module.css";

export default function RevenueOutput({ data }) {
  if (!data) return null;
  const { models = [], recommended_model, recommendation_rationale, revenue_projections, unit_economics } = data;

  return (
    <div className={styles.root}>
      {/* Recommendation banner */}
      {recommended_model && (
        <div className={styles.summaryBox} style={{ borderLeftColor: "#f59e0b" }}>
          <div className={styles.posHeader}>
            <span className={styles.sectionLabel}>Recommended Model</span>
            <span className={styles.strategyBadge} style={{ background: "rgba(245,158,11,0.12)", color: "#f59e0b", borderColor: "rgba(245,158,11,0.3)" }}>{recommended_model}</span>
          </div>
          <p className={styles.summaryText}>{recommendation_rationale}</p>
        </div>
      )}

      {/* Revenue models */}
      {models.length > 0 && (
        <div className={styles.section}>
          <span className={styles.sectionLabel}>Monetization Strategies</span>
          <div className={styles.revenueModels}>
            {models.map((m, i) => {
              const isRecommended = m.name === recommended_model;
              return (
                <div key={i} className={`${styles.revenueCard} ${isRecommended ? styles.revenueCardHighlight : ""}`}>
                  {isRecommended && <div className={styles.recommendedRibbon}>Recommended</div>}
                  <h4 className={styles.modelName}>{m.name}</h4>
                  <p className={styles.modelDesc}>{m.description}</p>

                  {/* Pricing tiers */}
                  {m.pricing_example?.tiers?.length > 0 && (
                    <div className={styles.tierRow}>
                      {m.pricing_example.tiers.map((t, j) => (
                        <div key={j} className={styles.tierCard}>
                          <span className={styles.tierName}>{t.tier}</span>
                          <span className={styles.tierPrice}>{t.price}</span>
                          <ul className={styles.tierFeatures}>
                            {(t.features || []).slice(0, 3).map((f, k) => <li key={k}>{f}</li>)}
                          </ul>
                        </div>
                      ))}
                    </div>
                  )}

                  <div className={styles.prosConsRow}>
                    <div>
                      <span className={styles.miniLabel} style={{ color: "#10b981" }}>Pros</span>
                      <ul className={styles.smallList}>
                        {(m.pros || []).map((p, j) => <li key={j}>{p}</li>)}
                      </ul>
                    </div>
                    <div>
                      <span className={styles.miniLabel} style={{ color: "#ef4444" }}>Cons</span>
                      <ul className={styles.smallList}>
                        {(m.cons || []).map((c, j) => <li key={j}>{c}</li>)}
                      </ul>
                    </div>
                  </div>
                  <p className={styles.arpuRow}><strong>ARPU:</strong> {m.arpu_estimate}</p>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Projections + Unit economics */}
      <div className={styles.grid2}>
        {revenue_projections && (
          <div className={styles.section}>
            <span className={styles.sectionLabel}>Revenue Projections</span>
            <div className={styles.projTable}>
              {[
                { label: "Year 1", data: revenue_projections.year1, color: "#60a5fa" },
                { label: "Year 2", data: revenue_projections.year2, color: "#6366f1" },
                { label: "Year 3", data: revenue_projections.year3, color: "#818cf8" },
              ].map(({ label, data: d, color }) => (
                <div key={label} className={styles.projRow}>
                  <span className={styles.projYear} style={{ color }}>{label}</span>
                  <span className={styles.projMrr}>{d?.mrr} MRR</span>
                  <span className={styles.projArr}>{d?.arr} ARR</span>
                  <span className={styles.projCustomers}>{d?.customers} customers</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {unit_economics && (
          <div className={styles.section}>
            <span className={styles.sectionLabel}>Unit Economics</span>
            <div className={styles.econGrid}>
              {[
                { label: "CAC", val: unit_economics.cac_estimate },
                { label: "LTV", val: unit_economics.ltv_estimate },
                { label: "LTV:CAC", val: unit_economics.ltv_cac_ratio },
                { label: "Payback", val: unit_economics.payback_period },
              ].map(({ label, val }) => (
                <div key={label} className={styles.econCard}>
                  <span className={styles.econLabel}>{label}</span>
                  <span className={styles.econVal}>{val}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
