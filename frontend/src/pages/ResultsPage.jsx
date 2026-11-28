import { useState } from "react";
import { useParams, useLocation, useNavigate } from "react-router-dom";
import { Download, RefreshCw, ArrowLeft, Zap } from "lucide-react";
import toast from "react-hot-toast";
import AgentOutputCard from "../components/AgentOutputCard";
import { api } from "../lib/api";
import styles from "./ResultsPage.module.css";

const TABS = [
  { key: "market_research", label: "Market",      emoji: "📊" },
  { key: "competitor",      label: "Competitors", emoji: "🎯" },
  { key: "revenue_model",   label: "Revenue",     emoji: "💰" },
  { key: "mvp_plan",        label: "MVP",         emoji: "🚀" },
  { key: "synthesis",       label: "Brief",       emoji: "🧠" },
  { key: "pitch_deck",      label: "Pitch Deck",  emoji: "📝" },
];

export default function ResultsPage() {
  const { runId } = useParams();
  const navigate  = useNavigate();
  const state     = useLocation().state;

  const domain        = state?.domain        || "";
  const selectedIdea  = state?.selectedIdea  || {};

  const [activeTab, setActiveTab]           = useState("market_research");
  const [outputs, setOutputs]               = useState(state?.agentOutputs || {});
  const [regenerating, setRegenerating]     = useState(null);
  const [downloading, setDownloading]       = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);

  const handleRegenerate = async (agentKey) => {
    setRegenerating(agentKey);
    try {
      const context = {
        domain,
        selected_idea: selectedIdea,
        ...outputs,
      };
      const result = await api.regenerateAgent(agentKey, runId, context);
      setOutputs((prev) => ({ ...prev, [agentKey]: result.output }));
      toast.success("Section regenerated!");
    } catch (err) {
      toast.error(err.message || "Regeneration failed");
    } finally {
      setRegenerating(null);
    }
  };

  const handleDownloadPdf = async () => {
    setDownloadingPdf(true);
    try {
      const blobUrl = await api.downloadFile(api.getPdfEndpoint(runId));
      const a = document.createElement("a");
      a.href = blobUrl;
      a.download = `${selectedIdea?.name || "startup"}_brief.pdf`;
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
      a.download = `${selectedIdea?.name || "startup"}_pitch.pptx`;
      a.click();
      URL.revokeObjectURL(blobUrl);
      toast.success("Pitch deck downloaded!");
    } catch (err) {
      toast.error(err.message || "Download failed");
    } finally {
      setDownloading(false);
    }
  };

  const currentOutput = outputs[activeTab];

  return (
    <div className={styles.page}>
      {/* Header */}
      <div className={styles.header}>
        <div className={styles.headerInner}>
          <button className="btn-secondary" onClick={() => navigate("/")}>
            <ArrowLeft size={14} /> New Blueprint
          </button>

          <div className={styles.ideaInfo}>
            <h1 className={styles.ideaName}>{selectedIdea?.name || "Startup Blueprint"}</h1>
            <p className={styles.ideaTagline}>{selectedIdea?.tagline}</p>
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
                <><Download size={14} /> Download Pitch Deck</>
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
        {currentOutput ? (
          <AgentOutputCard
            agentKey={activeTab}
            output={currentOutput}
            onRegenerate={handleRegenerate}
            isRegenerating={regenerating === activeTab}
          />
        ) : (
          <div className={styles.emptyState}>
            <Zap size={24} />
            <p>No data for this section</p>
          </div>
        )}
      </div>
    </div>
  );
}
