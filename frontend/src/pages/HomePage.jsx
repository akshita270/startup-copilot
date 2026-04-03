import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Zap, ArrowRight, Sparkles, BarChart3, Target, DollarSign, Rocket, Brain, FileText, Presentation } from "lucide-react";
import toast from "react-hot-toast";
import { api } from "../lib/api";
import IdeaCard from "../components/IdeaCard";
import styles from "./HomePage.module.css";

const DOMAIN_SUGGESTIONS = [
  "fintech", "healthtech", "edtech", "climate tech",
  "AI tools", "logistics", "legal tech", "food delivery",
  "real estate", "HR tech", "devtools", "mental health",
];

const AGENTS = [
  { icon: BarChart3, label: "Market Research",     color: "#06b6d4" },
  { icon: Target,    label: "Competitor Analysis", color: "#8b5cf6" },
  { icon: DollarSign,label: "Revenue Model",       color: "#f59e0b" },
  { icon: Rocket,    label: "MVP Planner",         color: "#10b981" },
  { icon: Brain,     label: "Synthesis",           color: "#7c3aed" },
  { icon: FileText,  label: "Pitch Generator",     color: "#ec4899" },
  { icon: Presentation, label: "PPTX Export",     color: "#f97316" },
];

export default function HomePage() {
  const navigate = useNavigate();
  const [domain, setDomain]           = useState("");
  const [isLoading, setIsLoading]     = useState(false);
  const [ideas, setIdeas]             = useState([]);
  const [selectedIdea, setSelectedIdea] = useState(null);
  const [customIdea, setCustomIdea]   = useState("");
  const [useCustom, setUseCustom]     = useState(false);
  const [step, setStep]               = useState(1); // 1: input, 2: select idea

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
        <div className={styles.heroBadge}>
          <Sparkles size={12} />
          Powered by Llama 3.3 · 7 AI Agents
        </div>
        <h1 className={styles.heroTitle}>
          Build your startup
          <br />
          <span className="gradient-text">blueprint in minutes</span>
        </h1>
        <p className={styles.heroSub}>
          Type a domain. Our AI pipeline generates market research, competitor analysis,
          revenue models, MVP plan, and an investor pitch deck — fully automated.
        </p>

        {/* Step 1 — Domain input */}
        {step === 1 && (
          <form onSubmit={handleGenerateIdeas} className={styles.inputForm}>
            <div className={styles.inputWrap}>
              <Zap size={18} className={styles.inputIcon} />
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
                {isLoading ? (
                  <>Generating ideas...</>
                ) : (
                  <>Generate Ideas <ArrowRight size={16} /></>
                )}
              </button>
            </div>
            {/* Suggestion chips */}
            <div className={styles.chips}>
              {DOMAIN_SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  type="button"
                  className={styles.chip}
                  onClick={() => setDomain(s)}
                >
                  {s}
                </button>
              ))}
            </div>
          </form>
        )}

        {/* Step 2 — Idea selection */}
        {step === 2 && (
          <div className={styles.ideasSection}>
            <div className={styles.ideasHeader}>
              <div>
                <h2 className={styles.ideasTitle}>Choose your startup idea</h2>
                <p className={styles.ideasSub}>
                  Domain: <strong style={{ color: "var(--accent-light)" }}>{domain}</strong> · {ideas.length} ideas generated
                </p>
              </div>
              <button
                className="btn-secondary"
                onClick={() => { setStep(1); setIdeas([]); setSelectedIdea(null); }}
              >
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

            {/* Custom idea option */}
            <div className={styles.customSection}>
              <button
                className={`${styles.customToggle} ${useCustom ? styles.customToggleActive : ""}`}
                onClick={() => setUseCustom((v) => !v)}
              >
                ✍️ Or enter your own custom idea
              </button>
              {useCustom && (
                <textarea
                  className={styles.customInput}
                  rows={3}
                  placeholder="Describe your startup idea in detail... (e.g. A B2B SaaS tool that helps HR teams automate onboarding using AI)"
                  value={customIdea}
                  onChange={(e) => setCustomIdea(e.target.value)}
                />
              )}
            </div>

            {/* CTA */}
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
                style={{ fontSize: "16px", padding: "14px 28px" }}
              >
                Launch AI Pipeline <Zap size={16} />
              </button>
            </div>
          </div>
        )}
      </section>

      {/* Agent pipeline preview */}
      <section className={styles.agentsSection}>
        <div className="container">
          <h2 className={styles.sectionTitle}>7 specialized AI agents</h2>
          <p className={styles.sectionSub}>Each agent runs sequentially, passing context forward</p>
          <div className={styles.agentsRow}>
            {AGENTS.map(({ icon: Icon, label, color }, i) => (
              <div key={label} className={styles.agentPill}>
                <div className={styles.agentStep} style={{ background: color + "20", color }}>
                  {i + 1}
                </div>
                <div className={styles.agentIcon} style={{ color }}>
                  <Icon size={16} />
                </div>
                <span className={styles.agentLabel}>{label}</span>
                {i < AGENTS.length - 1 && <ArrowRight size={12} className={styles.agentArrow} />}
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
