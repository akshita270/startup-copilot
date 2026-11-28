import styles from "./IdeaCard.module.css";

const CATEGORY_COLORS = {
  "B2B SaaS":        { bg: "rgba(79,70,229,0.1)",   color: "#4f46e5", border: "rgba(79,70,229,0.2)"   },
  "B2C App":         { bg: "rgba(8,145,178,0.1)",   color: "#0ea5e9", border: "rgba(8,145,178,0.2)"  },
  "Marketplace":     { bg: "rgba(245,158,11,0.1)",  color: "#f59e0b", border: "rgba(245,158,11,0.2)" },
  "API/Dev Tools":   { bg: "rgba(99,102,241,0.1)",  color: "#818cf8", border: "rgba(99,102,241,0.2)" },
  "Consumer":        { bg: "rgba(249,115,22,0.1)",  color: "#f97316", border: "rgba(249,115,22,0.2)" },
  "Enterprise":      { bg: "rgba(107,114,128,0.1)", color: "#9ca3af", border: "rgba(107,114,128,0.2)"},
};

export default function IdeaCard({ idea, selected, onSelect }) {
  const catStyle = CATEGORY_COLORS[idea.category] || CATEGORY_COLORS["B2B SaaS"];

  return (
    <div
      className={`${styles.card} ${selected ? styles.selected : ""}`}
      onClick={() => onSelect(idea)}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => e.key === "Enter" && onSelect(idea)}
    >
      {selected && <div className={styles.selectedBadge}>Selected</div>}

      <div className={styles.header}>
        <h3 className={styles.name}>{idea.name}</h3>
        <span
          className={styles.category}
          style={{ background: catStyle.bg, color: catStyle.color, borderColor: catStyle.border }}
        >
          {idea.category}
        </span>
      </div>

      <p className={styles.tagline}>{idea.tagline}</p>

      <div className={styles.section}>
        <span className={styles.sectionLabel}>Problem</span>
        <p className={styles.sectionText}>{idea.problem}</p>
      </div>

      <div className={styles.row}>
        <div className={styles.section}>
          <span className={styles.sectionLabel}>Target User</span>
          <p className={styles.sectionText}>{idea.target_user}</p>
        </div>
      </div>

      <div className={styles.uvp}>
        <span className={styles.sectionLabel}>UVP</span>
        <p className={styles.sectionText}>{idea.uvp}</p>
      </div>
    </div>
  );
}
