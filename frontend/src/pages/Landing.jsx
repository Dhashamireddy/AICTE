import { useEffect } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  ArrowRight, Building2, ClipboardList, FileDown, FileText,
  IndianRupee, MessageSquareText, ShieldCheck,
} from "lucide-react";

const STEPS = [
  { title: "Describe your institution", text: "Enter your institution details, the course you want to introduce, and the infrastructure you already have." },
  { title: "Choose the handbook edition", text: "Pick the AICTE handbook edition that applies, so guidance never mixes old and current rules." },
  { title: "Get your guidance", text: "See the requirements that apply to you, tick off infrastructure and document checklists, and view a fee estimate." },
  { title: "Ask and download", text: "Ask the AI assistant about the handbook with page references, then download your guidance report." },
];

const FEATURES = [
  { icon: ClipboardList, title: "Requirements engine", text: "Requirements filtered by institution type, course level and application category, each with its handbook reference." },
  { icon: Building2, title: "Infrastructure checklist", text: "Classrooms, laboratories, library, faculty and equipment, with progress you can update as you prepare." },
  { icon: FileText, title: "Document checklist", text: "A clear list of documents to prepare, with the condition that applies and the source section." },
  { icon: IndianRupee, title: "Fee estimation", text: "A transparent calculation with a line-by-line breakdown, stated assumptions and unverified amounts clearly marked." },
  { icon: MessageSquareText, title: "AI handbook assistant", text: "Ask questions in plain language. Answers come from retrieved handbook passages with section and page numbers." },
  { icon: FileDown, title: "Guidance report", text: "Download a structured PDF summarising requirements, checklists, fees and any unverified information." },
];

export default function Landing() {
  const { hash } = useLocation();

  // Scrolls to a section when the URL has e.g. /#features
  useEffect(() => {
    if (hash) {
      document.getElementById(hash.slice(1))?.scrollIntoView({ behavior: "smooth" });
    }
  }, [hash]);

  return (
    <>
      {/* Hero */}
      <section className="hero-section">
        <div className="container hero-grid">
          <div>
            <p className="eyebrow">For technical institutions</p>
            <h1>Understand AICTE approval requirements for your new course</h1>
            <p className="lead">
              Turn lengthy handbooks into clear, structured guidance: what applies to your
              institution, what to prepare, and what it may cost.
            </p>
            <div className="hero-actions">
              <Link to="/apply" className="btn btn-primary">
                Start application <ArrowRight size={18} aria-hidden="true" />
              </Link>
              <Link to="/#how-it-works" className="btn btn-secondary">See how it works</Link>
            </div>
          </div>

          <aside className="preview-card" aria-label="Illustrative preview">
            <p className="preview-label">Illustrative preview, not real requirements</p>
            <ul className="preview-list">
              <li><span>Infrastructure checklist</span><span className="chip chip-progress">In progress</span></li>
              <li><span>Document checklist</span><span className="chip chip-pending">Pending</span></li>
              <li><span>Fee estimate</span><span className="chip chip-warn">Unverified</span></li>
            </ul>
            <div className="preview-bar" aria-hidden="true"><div className="preview-bar-fill" /></div>
            <p className="preview-note">Verified and unverified information are always shown separately.</p>
          </aside>
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="section">
        <div className="container">
          <h2>How it works</h2>
          <p className="section-sub">Four steps from questions to a guidance report.</p>
          <ol className="steps">
            {STEPS.map((step, index) => (
              <li key={step.title} className="step-card">
                <span className="step-number" aria-hidden="true">{index + 1}</span>
                <h3>{step.title}</h3>
                <p>{step.text}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="section section-alt">
        <div className="container">
          <h2>Features</h2>
          <p className="section-sub">Everything an institution needs to prepare, in one place.</p>
          <div className="feature-grid">
            {FEATURES.map(({ icon: Icon, title, text }) => (
              <article key={title} className="feature-card">
                <span className="feature-icon"><Icon size={22} aria-hidden="true" /></span>
                <h3>{title}</h3>
                <p>{text}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* About */}
      <section id="about" className="section">
        <div className="container about-grid">
          <div>
            <h2>About this project</h2>
            <p>
              The AICTE approval process involves extensive handbooks, regulations, eligibility
              conditions, infrastructure requirements and fee structures. Institutions planning a
              new course often struggle to see which requirements apply to their situation.
            </p>
            <p>
              This portal converts that complexity into understandable, actionable guidance. It
              is built for institutions and the people who prepare approval applications. It is
              not a student eligibility tool.
            </p>
          </div>
          <div className="trust-card">
            <ShieldCheck size={28} aria-hidden="true" />
            <h3>Built to be honest about what it knows</h3>
            <p>
              Every requirement and fee shows its handbook source, and anything that has not been
              checked against the official handbook is clearly marked as unverified. This is an
              academic prototype and does not replace official AICTE guidance.
            </p>
          </div>
        </div>
      </section>

      {/* Closing call to action */}
      <section className="cta-band">
        <div className="container cta-inner">
          <h2>Ready to prepare your application?</h2>
          <Link to="/apply" className="btn btn-light">
            Start application <ArrowRight size={18} aria-hidden="true" />
          </Link>
        </div>
      </section>
    </>
  );
}