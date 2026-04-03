import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { ArrowLeft, Download, RefreshCw, AlertCircle, Clock } from "lucide-react";
import toast from "react-hot-toast";
import AgentOutputCard from "../components/AgentOutputCard";
import { api } from "../lib/api";
import styles from "./RunDetailPage.module.css";

const TABS = [
  { key: "market_research", label: "Market",      emoji: "📊" },
  { key: "competitor",      label: "Competitors", emoji: "🎯" },
  { key: "revenue_model",   label: "Revenue",     emoji: "💰" },
  { key: "mvp_plan",        label: "MVP",         emoji: "🚀" },
  { key: "synthesis",       label: "Brief",       emoji: "🧠" },
  { key: "pitch_deck",      label: "Pitch Deck",  emoji: "📝" },
];

export default function RunDetailPage() {
  const { runId }    = useParams();
  const navigate     = useNavigate();
  const [run, setRun]     = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState(null);
  const [activeTab, setActiveTab] = useState("market_research");
  const [downloading, setDownloading] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [regenerating, setRegenerating] = useState(null);

  useEffect(() => {
    const fetchRun = async () => {
      setLoading(true);
      try {
        const data = await api.getRun(runId);
        setRun(data);
      } catch (err) {
        setError(err.message || "Failed to load run");
      } finally {
        setLoading(false);
      }
    };
    fetchRun();
  }, [runId]);

  const handleDownloadPdf = async () => {
    setDownloadingPdf(true);
    try {
      const blobUrl = await api.downloadFile(api.getPdfEndpoint(runId));
      const a = document.createElement("a");
      a.href = blobUrl;
      a.download = `${run?.selected_idea?.name || "startup"}_brief.pdf`;
      a.click();
      URL.revokeObjectURL(blobUrl);
      toast.success("PDF brief downloaded!");
    } catch (err) {
      toast.error(err.message || "PDF download failed");
    } finally {
      setDownloadingPdf(false);
    }
  };

  const handleDownloadPptx = async () => {
    setDownloading(true);
    try {
      const blobUrl = await api.downloadFile(api.getPptxEndpoint(runId));
      const a = document.createElement("a");
      a.href = blobUrl;
      a.download = `${run?.selected_idea?.name || "startup"}_pitch.pptx`;
      a.click();
      URL.revokeObjectURL(blobUrl);
      toast.success("Pitch deck downloaded!");
    } catch (err) {
      toast.error(err.message || "Download failed");
    } finally {
      setDownloading(false);
    }
  };

  const handleRegenerate = async (agentKey) => {
    setRegenerating(agentKey);
    try {
      const context = {
        domain: run?.domain,
        selected_idea: run?.selected_idea,
        ...(run?.agent_outputs || {}),
      };
      const result = await api.regenerateAgent(agentKey, runId, context);
      setRun((prev) => ({
        ...prev,
        agent_outputs: { ...prev.agent_outputs, [agentKey]: result.output },
      }));
      toast.success("Section regenerated!");
    } catch (err) {
      toast.error(err.message || "Regeneration failed");
    } finally {
      setRegenerating(null);
    }
  };

  const formatDate = (iso) => {
    if (!iso) return "—";
    return new Date(iso).toLocaleDateString("en-US", {
      month: "long", day: "numeric", year: "numeric",
      hour: "2-digit", minute: "2-digit"
    });
  };

  if (loading) {
    return (
      <div className={styles.loadingPage}>
        <div className={styles.spinner} />
        <p>Loading blueprint...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className={styles.errorPage}>
        <AlertCircle size={24} />
        <p>{error}</p>
        <button className="btn-secondary" onClick={() => navigate("/history")}>
          ← Back to History
        </button>
      </div>
    );
  }

  const idea    = run?.selected_idea || {};
  const outputs = run?.agent_outputs  || {};

  return (
    <div className={styles.page}>
      {/* Header */}
      <div className={styles.header}>
        <div className={styles.headerInner}>
          <button className="btn-secondary" onClick={() => navigate("/history")}>
            <ArrowLeft size={14} /> History
          </button>

          <div className={styles.ideaInfo}>
            <h1 className={styles.ideaName}>{idea.name || "Startup Blueprint"}</h1>
            <div className={styles.ideaMeta}>
              <span className={styles.domainBadge}>{run?.domain}</span>
              <span className={styles.dateMeta}>
                <Clock size={11} />
                {formatDate(run?.created_at)}
              </span>
            </div>
          </div>

          <div className={styles.downloadGroup}>
            <button
              className="btn-secondary"
              onClick={handleDownloadPdf}
              disabled={downloadingPdf}
            >
              {downloadingPdf ? (
                <><RefreshCw size={14} className={styles.spin} /> Generating...</>
              ) : (
                <><Download size={14} /> Download PDF</>
              )}
            </button>
            <button
              className="btn-primary"
              onClick={handleDownloadPptx}
              disabled={downloading}
            >
              {downloading ? (
                <><RefreshCw size={14} className={styles.spin} /> Generating...</>
              ) : (
                <><Download size={14} /> Download Pitch</>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className={styles.tabsBar}>
        <div className={styles.tabsInner}>
          {TABS.map((tab) => (
            <button
              key={tab.key}
              className={`${styles.tab} ${activeTab === tab.key ? styles.tabActive : ""}`}
              onClick={() => setActiveTab(tab.key)}
            >
              <span>{tab.emoji}</span>
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Content */}
      <div className={styles.content}>
        {outputs[activeTab] ? (
          <AgentOutputCard
            agentKey={activeTab}
            output={outputs[activeTab]}
            onRegenerate={handleRegenerate}
            isRegenerating={regenerating === activeTab}
          />
        ) : (
          <div className={styles.emptyState}>
            <p>No data for this section</p>
          </div>
        )}
      </div>
    </div>
  );
}
