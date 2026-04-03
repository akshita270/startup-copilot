import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Clock, ChevronRight, Zap, AlertCircle, RefreshCw } from "lucide-react";
import { api } from "../lib/api";
import styles from "./HistoryPage.module.css";

export default function HistoryPage() {
  const navigate            = useNavigate();
  const [runs, setRuns]     = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError]   = useState(null);

  const fetchRuns = async () => {
    setLoading(true);
    setError(null);
    try {
      const { runs: data } = await api.getRuns();
      setRuns(data);
    } catch (err) {
      setError(err.message || "Failed to load history");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchRuns(); }, []);

  const formatDate = (iso) => {
    if (!iso) return "—";
    const d = new Date(iso);
    return d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }) +
      " · " + d.toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit" });
  };

  return (
    <div className={styles.page}>
      <div className={styles.inner}>
        {/* Header */}
        <div className={styles.header}>
          <div>
            <h1 className={styles.title}>Run History</h1>
            <p className={styles.subtitle}>Your past startup blueprint generations</p>
          </div>
          <div className={styles.headerRight}>
            <button className="btn-secondary" onClick={fetchRuns} disabled={loading}>
              <RefreshCw size={14} className={loading ? styles.spin : ""} />
              Refresh
            </button>
            <button className="btn-primary" onClick={() => navigate("/")}>
              <Zap size={14} /> New Blueprint
            </button>
          </div>
        </div>

        {/* States */}
        {loading && (
          <div className={styles.loadingGrid}>
            {[1, 2, 3].map((i) => (
              <div key={i} className={`skeleton ${styles.skeletonCard}`} />
            ))}
          </div>
        )}

        {error && !loading && (
          <div className={styles.errorState}>
            <AlertCircle size={20} />
            <p>{error}</p>
            <button className="btn-secondary" onClick={fetchRuns}>Try again</button>
          </div>
        )}

        {!loading && !error && runs.length === 0 && (
          <div className={styles.emptyState}>
            <Clock size={40} className={styles.emptyIcon} />
            <h3>No blueprints yet</h3>
            <p>Generate your first startup blueprint to see it here.</p>
            <button className="btn-primary" onClick={() => navigate("/")}>
              <Zap size={14} /> Get Started
            </button>
          </div>
        )}

        {!loading && runs.length > 0 && (
          <div className={styles.grid}>
            {runs.map((run) => {
              const idea = run.selected_idea || {};
              return (
                <div
                  key={run.id}
                  className={styles.runCard}
                  onClick={() => navigate(`/history/${run.id}`)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => e.key === "Enter" && navigate(`/history/${run.id}`)}
                >
                  <div className={styles.cardTop}>
                    <div className={styles.domainBadge}>{run.domain}</div>
                    <span className={`${styles.statusBadge} ${run.status === "completed" ? styles.statusDone : ""}`}>
                      {run.status || "completed"}
                    </span>
                  </div>

                  <h3 className={styles.cardName}>{idea.name || "Unnamed Startup"}</h3>
                  <p className={styles.cardTagline}>{idea.tagline || "—"}</p>

                  <div className={styles.cardFooter}>
                    <span className={styles.cardDate}>
                      <Clock size={11} />
                      {formatDate(run.created_at)}
                    </span>
                    <ChevronRight size={16} className={styles.cardArrow} />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
