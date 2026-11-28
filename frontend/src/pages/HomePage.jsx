import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Zap, ArrowRight, BarChart3, Target, DollarSign, Rocket, Brain, FileText, Presentation, TrendingUp, Clock, Users } from "lucide-react";
import toast from "react-hot-toast";
import { api } from "../lib/api";
import IdeaCard from "../components/IdeaCard";
import styles from "./HomePage.module.css";

const DOMAIN_SUGGESTIONS = [
  "fintech", "healthtech", "edtech", "climate tech",
  "AI tools", "logistics", "legal tech", "devtools",
];

const AGENTS = [
  { icon: BarChart3,    label: "Market Research",     color: "#16a34a" },
  { icon: Target,       label: "Competitor Analysis", color: "#0891b2" },
  { icon: DollarSign,   label: "Revenue Model",       color: "#f59e0b" },
  { icon: Rocket,       label: "MVP Planner",         color: "#84cc16" },
  { icon: Brain,        label: "Synthesis",           color: "#a855f7" },
  { icon: FileText,     label: "Pitch Generator",     color: "#f97316" },
  { icon: Presentation, label: "PPTX Export",         color: "#6b7280" },
];

const STATS = [
  { icon: TrendingUp, value: "7",     label: "AI Agents"    },
  { icon: Clock,      value: "< 3min", label: "Avg Runtime" },
  { icon: Users,      value: "500+",  label: "Blueprints"   },
];

export default function HomePage() {
  const navigate = useNavigate();
  const [domain, setDomain]           = useState("");
  const [isLoading, setIsLoading]     = useState(false);
  const [ideas, setIdeas]             = useState([]);
  const [selectedIdea, setSelectedIdea] = useState(null);
  const [customIdea, setCustomIdea]   = useState("");
  const [useCustom, setUseCustom]     = useState(false);
  const [step, setStep]               = useState(1);

  const handleGenerateIdeas = async (e) => {
    e.preventDefault();
    if (!domain.trim()) return toast.error("Please enter a domain or idea");
    setIsLoading(true);
    try {
      const { ideas: generated } = await api.generateIdeas(domain.trim());
      setIdeas(generated);
      setStep(2);
      toast.success(`Generated ${generated.length} startup ideas!`);
    } catch (err) {
      toast.error(err.message || "Failed to generate ideas");
    } finally {
      setIsLoading(false);
    }
  };

  const handleLaunchPipeline = () => {
    const idea = useCustom
      ? { name: "Custom Idea", tagline: customIdea, problem: customIdea, target_user: "TBD", uvp: customIdea, category: "B2B SaaS" }
      : selectedIdea;

    if (!idea) return toast.error("Please select or enter an idea");
    navigate("/pipeline", { state: { domain, selectedIdea: idea } });
  };

  return (
    <div className={styles.page}>
      {/* Hero */}
      <section className={styles.hero}>
        <div className={styles.heroBg} aria-hidden="true" />

        {step === 1 ? (
          <div className={styles.heroContent}>
            <div className={styles.heroBadge}>
              <Zap size={11} />
              7 AI Agents · Fully Automated
            </div>

            <h1 className={styles.heroTitle}>
              Turn any idea into a
              <br />
              <span className={styles.heroAccent}>startup blueprint</span>
            </h1>

            <p className={styles.heroSub}>
              Enter a domain. Our AI pipeline generates market research, competitor analysis,
              revenue models, MVP plan, and an investor pitch deck — in under 3 minutes.
            </p>

            {/* Stats row */}
            <div className={styles.statsRow}>
              {STATS.map(({ icon: Icon, value, label }) => (
                <div key={label} className={styles.stat}>
                  <Icon size={14} className={styles.statIcon} />
                  <span className={styles.statValue}>{value}</span>
                  <span className={styles.statLabel}>{label}</span>
                </div>
              ))}
            </div>

            <form onSubmit={handleGenerateIdeas} className={styles.inputForm}>
              <div className={styles.inputWrap}>
                <input
                  className={styles.input}
                  type="text"
                  placeholder='e.g. "fintech" or "AI tools for lawyers"'
                  value={domain}
                  onChange={(e) => setDomain(e.target.value)}
                  disabled={isLoading}
                  autoFocus
                />
                <button
                  type="submit"
                  className={`btn-primary ${styles.submitBtn}`}
                  disabled={isLoading || !domain.trim()}
                >
                  {isLoading ? "Generating…" : (
                    <><span>Generate Ideas</span> <ArrowRight size={15} /></>
                  )}
                </button>
              </div>
              <div className={styles.chips}>
                {DOMAIN_SUGGESTIONS.map((s) => (
                  <button key={s} type="button" className={styles.chip} onClick={() => setDomain(s)}>
                    {s}
                  </button>
                ))}
              </div>
            </form>
          </div>
        ) : (
          <div className={styles.ideasSection}>
            <div className={styles.ideasHeader}>
              <div>
                <h2 className={styles.ideasTitle}>Choose your startup idea</h2>
                <p className={styles.ideasSub}>
                  Domain: <strong style={{ color: "var(--accent-light)" }}>{domain}</strong> · {ideas.length} ideas generated
                </p>
              </div>
              <button className="btn-secondary" onClick={() => { setStep(1); setIdeas([]); setSelectedIdea(null); }}>
                ← Change domain
              </button>
            </div>

            <div className={styles.ideasGrid}>
              {ideas.map((idea, i) => (
                <IdeaCard
                  key={i}
                  idea={idea}
                  selected={selectedIdea?.name === idea.name && !useCustom}
                  onSelect={(idea) => { setSelectedIdea(idea); setUseCustom(false); }}
                />
              ))}
            </div>

            <div className={styles.customSection}>
              <button
                className={`${styles.customToggle} ${useCustom ? styles.customToggleActive : ""}`}
                onClick={() => setUseCustom((v) => !v)}
              >
                ✍️ Or enter your own idea
              </button>
              {useCustom && (
                <textarea
                  className={styles.customInput}
                  rows={3}
                  placeholder="Describe your startup idea in detail…"
                  value={customIdea}
                  onChange={(e) => setCustomIdea(e.target.value)}
                />
              )}
            </div>

            <div className={styles.ctaRow}>
              <div className={styles.ctaInfo}>
                {useCustom
                  ? customIdea ? "✓ Custom idea ready" : "Enter your idea above"
                  : selectedIdea ? `✓ Selected: ${selectedIdea.name}` : "Select an idea above"}
              </div>
              <button
                className="btn-primary"
                onClick={handleLaunchPipeline}
                disabled={useCustom ? !customIdea.trim() : !selectedIdea}
                style={{ fontSize: "15px", padding: "12px 28px" }}
              >
                Launch AI Pipeline <Zap size={15} />
              </button>
            </div>
          </div>
        )}
      </section>

      {/* Agent pipeline row */}
      <section className={styles.agentsSection}>
        <div className="container">
          <p className={styles.agentsSectionLabel}>Pipeline · 7 specialized agents run in sequence</p>
          <div className={styles.agentsRow}>
            {AGENTS.map(({ icon: Icon, label, color }, i) => (
              <div key={label} className={styles.agentPill}>
                <div className={styles.agentIcon} style={{ background: color + "18", color }}>
                  <Icon size={15} />
                </div>
                <span className={styles.agentLabel}>{label}</span>
                {i < AGENTS.length - 1 && (
                  <ArrowRight size={11} className={styles.agentArrow} />
                )}
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
