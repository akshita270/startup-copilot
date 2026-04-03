import styles from "./IdeaCard.module.css";

const CATEGORY_COLORS = {
  "B2B SaaS":        { bg: "rgba(124,58,237,0.12)", color: "#8b5cf6", border: "rgba(124,58,237,0.25)" },
  "B2C App":         { bg: "rgba(6,182,212,0.12)",  color: "#06b6d4", border: "rgba(6,182,212,0.25)" },
  "Marketplace":     { bg: "rgba(245,158,11,0.12)", color: "#f59e0b", border: "rgba(245,158,11,0.25)" },
  "API/Dev Tools":   { bg: "rgba(16,185,129,0.12)", color: "#10b981", border: "rgba(16,185,129,0.25)" },
  "Consumer":        { bg: "rgba(239,68,68,0.12)",  color: "#ef4444", border: "rgba(239,68,68,0.25)" },
  "Enterprise":      { bg: "rgba(99,102,241,0.12)", color: "#818cf8", border: "rgba(99,102,241,0.25)" },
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
