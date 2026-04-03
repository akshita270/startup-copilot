import { useEffect, useRef } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { CheckCircle2, XCircle, Zap } from "lucide-react";
import toast from "react-hot-toast";
import { usePipeline } from "../hooks/usePipeline";
import PipelineTracker from "../components/PipelineTracker";
import AgentOutputCard from "../components/AgentOutputCard";
import styles from "./PipelinePage.module.css";

const AGENT_ORDER = [
  "market_research",
  "competitor",
  "revenue_model",
  "mvp_plan",
  "synthesis",
  "pitch_deck",
];

export default function PipelinePage() {
  const location = useLocation();
  const navigate = useNavigate();
  const { domain, selectedIdea } = location.state || {};
  const hasStarted = useRef(false);

  const {
    status,
    agentStates,
    currentAgent,
    agentOutputs,
    runId,
    error,
    runPipeline,
    regenerateAgent,
  } = usePipeline();

  useEffect(() => {
    if (!domain || !selectedIdea) {
      navigate("/");
      return;
    }
    if (hasStarted.current) return;
    hasStarted.current = true;
    runPipeline(domain, selectedIdea);
  }, []);  // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (status === "done" && runId) {
      toast.success("Pipeline complete! Your startup blueprint is ready.");
    }
    if (status === "error") {
      toast.error(error || "Pipeline failed");
    }
  }, [status, runId, error]);

  const handleRegenerate = async (agentKey) => {
    const context = {
      domain,
      selected_idea: selectedIdea,
      ...agentOutputs,
    };
    try {
      await regenerateAgent(agentKey, context);
      toast.success("Section regenerated!");
    } catch (err) {
      toast.error(err.message || "Regeneration failed");
    }
  };

  const completedCount = Object.values(agentStates).filter((s) => s === "done").length;
  const totalAgents = AGENT_ORDER.length;
  const progress = Math.round((completedCount / totalAgents) * 100);

  if (!domain || !selectedIdea) return null;

  return (
    <div className={styles.page}>
      {/* Top bar */}
      <div className={styles.topBar}>
        <div className={styles.topBarInner}>
          <div className={styles.topBarLeft}>
            <div className={styles.domainTag}>
              <Zap size={12} />
              {domain}
            </div>
            <span className={styles.ideaName}>{selectedIdea.name}</span>
          </div>
          <div className={styles.topBarRight}>
            {status === "running" && (
              <div className={styles.progressWrap}>
                <div className={styles.progressBar}>
                  <div className={styles.progressFill} style={{ width: `${progress}%` }} />
                </div>
                <span className={styles.progressText}>{progress}%</span>
              </div>
            )}
            {status === "done" && (
              <div className={styles.doneTag}>
                <CheckCircle2 size={14} />
                Pipeline Complete
              </div>
            )}
            {status === "error" && (
              <div className={styles.errorTag}>
                <XCircle size={14} />
                Pipeline Error
              </div>
            )}
            {status === "done" && runId && (
              <button
                className="btn-primary"
                onClick={() => navigate(`/results/${runId}`, {
                  state: { domain, selectedIdea, agentOutputs, runId }
                })}
                style={{ padding: "8px 18px", fontSize: "14px" }}
              >
                View Full Results →
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Main layout */}
      <div className={styles.layout}>
        {/* Sidebar tracker */}
        <aside className={styles.sidebar}>
          <PipelineTracker agentStates={agentStates} currentAgent={currentAgent} />

          {selectedIdea && (
            <div className={styles.ideaSummary}>
              <span className={styles.sideLabel}>Running for</span>
              <p className={styles.ideaSummaryName}>{selectedIdea.name}</p>
              <p className={styles.ideaSummaryTagline}>{selectedIdea.tagline}</p>
            </div>
          )}
        </aside>

        {/* Agent outputs stream */}
        <main className={styles.outputs}>
          {status === "running" && completedCount === 0 && (
            <div className={styles.startingCard}>
              <div className={styles.spinner} />
              <div>
                <p className={styles.startingTitle}>AI agents are starting up...</p>
                <p className={styles.startingDesc}>
                  The pipeline will run 6 agents sequentially. Results appear here as each agent completes.
                </p>
              </div>
            </div>
          )}

          {AGENT_ORDER.map((key) => {
            const output = agentOutputs[key];
            if (!output) return null;
            return (
              <AgentOutputCard
                key={key}
                agentKey={key}
                output={output}
                onRegenerate={status === "done" ? handleRegenerate : null}
                isRegenerating={agentStates[key] === "running" && status !== "running"}
              />
            );
          })}

          {status === "done" && runId && (
            <div className={styles.completeBanner}>
              <div className={styles.completeBannerIcon}>🎉</div>
              <div>
                <h3 className={styles.completeBannerTitle}>Your startup blueprint is ready!</h3>
                <p className={styles.completeBannerDesc}>
                  All 6 agents completed. View the full structured dashboard or download your pitch deck.
                </p>
              </div>
              <button
                className="btn-primary"
                onClick={() => navigate(`/results/${runId}`, {
                  state: { domain, selectedIdea, agentOutputs, runId }
                })}
              >
                View Dashboard →
              </button>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
