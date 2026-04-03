import styles from "./Output.module.css";

const LAYOUT_COLORS = {
  cover:    "#7c3aed",
  content:  "#06b6d4",
  metrics:  "#10b981",
  table:    "#f59e0b",
  timeline: "#8b5cf6",
  team:     "#ec4899",
  cta:      "#ef4444",
};

export default function PitchOutput({ data }) {
  if (!data) return null;
  const { deck_title, slides = [] } = data;

  return (
    <div className={styles.root}>
      {deck_title && (
        <div className={styles.deckTitle}>
          <span className={styles.sectionLabel}>Pitch Deck</span>
          <h3 className={styles.deckName}>{deck_title}</h3>
          <span className={styles.slideCount}>{slides.length} slides</span>
        </div>
      )}

      <div className={styles.slidesList}>
        {slides.map((slide) => {
          const color = LAYOUT_COLORS[slide.layout] || "#7c3aed";
          return (
            <div key={slide.slide_number} className={styles.slideCard}>
              {/* Slide number + layout badge */}
              <div className={styles.slideHeader}>
                <div className={styles.slideNumWrap} style={{ background: color + "20", borderColor: color + "40" }}>
                  <span className={styles.slideNum} style={{ color }}>{String(slide.slide_number).padStart(2, "0")}</span>
                </div>
                <div className={styles.slideTitleWrap}>
                  <h4 className={styles.slideTitle}>{slide.title}</h4>
                  <span className={styles.layoutBadge} style={{ color, background: color + "15", borderColor: color + "30" }}>
                    {slide.layout}
                  </span>
                </div>
              </div>

              {/* Key points */}
              {slide.key_points?.length > 0 && (
                <div className={styles.slidePoints}>
                  {slide.key_points.map((pt, i) => (
                    <div key={i} className={styles.slidePoint}>
                      <span className={styles.slideBullet} style={{ background: color }} />
                      <span>{pt}</span>
                    </div>
                  ))}
                </div>
              )}

              {/* Speaker notes */}
              {slide.speaker_notes && (
                <div className={styles.speakerNotes}>
                  <span className={styles.miniLabel}>Speaker Notes</span>
                  <p className={styles.notesText}>{slide.speaker_notes}</p>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
