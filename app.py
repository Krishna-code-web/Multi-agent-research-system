import streamlit as st
import time
import sys
import io
from contextlib import redirect_stdout

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ResearchMind · Multi-Agent AI",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Serif+Display:ital@0;1&family=DM+Sans:wght@300;400;500;600&display=swap');

/* ── Global reset ── */
html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

/* ── Root palette ── */
:root {
    --bg:        #0A0C10;
    --surface:   #111318;
    --border:    #1E2230;
    --accent:    #5FFBA8;
    --accent2:   #FF6B6B;
    --accent3:   #FFD166;
    --muted:     #4A5568;
    --text:      #E2E8F0;
    --text-dim:  #718096;
}

/* ── Streamlit scaffolding overrides ── */
.stApp { background: var(--bg); color: var(--text); }
.block-container { padding: 2rem 3rem 4rem; max-width: 1100px; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: var(--surface);
    border-right: 1px solid var(--border);
}
[data-testid="stSidebar"] .stMarkdown p { color: var(--text-dim); font-size: .85rem; }
[data-testid="stSidebar"] hr { border-color: var(--border); margin: 1rem 0; }

/* ── Hero header ── */
.hero {
    text-align: center;
    padding: 2.5rem 0 1.5rem;
    border-bottom: 1px solid var(--border);
    margin-bottom: 2.5rem;
}
.hero-badge {
    display: inline-block;
    background: linear-gradient(135deg, #5FFBA820, #5FFBA808);
    border: 1px solid #5FFBA840;
    color: var(--accent);
    font-family: 'Space Mono', monospace;
    font-size: .7rem;
    letter-spacing: .15em;
    text-transform: uppercase;
    padding: .35rem 1rem;
    border-radius: 2rem;
    margin-bottom: 1.2rem;
}
.hero-title {
    font-family: 'DM Serif Display', serif;
    font-size: 3.2rem;
    line-height: 1.1;
    background: linear-gradient(135deg, #E2E8F0 0%, #5FFBA8 60%, #A78BFA 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin: 0 0 .6rem;
}
.hero-sub {
    color: var(--text-dim);
    font-size: 1rem;
    font-weight: 300;
    letter-spacing: .03em;
}

/* ── Input card ── */
.input-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 1.8rem 2rem;
    margin-bottom: 2rem;
}
.input-label {
    font-family: 'Space Mono', monospace;
    font-size: .72rem;
    color: var(--accent);
    letter-spacing: .12em;
    text-transform: uppercase;
    margin-bottom: .6rem;
}

/* ── Streamlit text input ── */
.stTextInput > div > div > input {
    background: #0D0F14 !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    color: var(--text) !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 1rem !important;
    padding: .85rem 1.1rem !important;
    caret-color: var(--accent);
    transition: border-color .2s;
}
.stTextInput > div > div > input:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 3px #5FFBA815 !important;
}

/* ── Primary button ── */
.stButton > button {
    width: 100%;
    background: linear-gradient(135deg, #5FFBA8, #38D9A9) !important;
    color: #0A0C10 !important;
    font-family: 'Space Mono', monospace !important;
    font-size: .8rem !important;
    font-weight: 700 !important;
    letter-spacing: .08em !important;
    border: none !important;
    border-radius: 10px !important;
    padding: .85rem 2rem !important;
    cursor: pointer !important;
    transition: all .2s ease !important;
    text-transform: uppercase;
}
.stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 24px #5FFBA828 !important;
}
.stButton > button:active { transform: translateY(0) !important; }

/* ── Pipeline timeline ── */
.pipeline {
    display: flex;
    align-items: flex-start;
    gap: 0;
    margin-bottom: 2.5rem;
    overflow-x: auto;
    padding-bottom: .5rem;
}
.pipe-step {
    flex: 1;
    min-width: 140px;
    display: flex;
    flex-direction: column;
    align-items: center;
    position: relative;
}
.pipe-step:not(:last-child)::after {
    content: '';
    position: absolute;
    top: 20px;
    right: -50%;
    width: 100%;
    height: 2px;
    background: var(--border);
    z-index: 0;
}
.pipe-step.active:not(:last-child)::after,
.pipe-step.done:not(:last-child)::after {
    background: linear-gradient(90deg, var(--accent), var(--border));
}
.pipe-icon {
    width: 42px; height: 42px;
    border-radius: 50%;
    background: var(--surface);
    border: 2px solid var(--border);
    display: flex; align-items: center; justify-content: center;
    font-size: 1.1rem;
    position: relative; z-index: 1;
    transition: all .4s ease;
}
.pipe-step.active .pipe-icon {
    border-color: var(--accent);
    box-shadow: 0 0 16px #5FFBA840;
    animation: pulse-ring .9s ease-in-out infinite;
}
.pipe-step.done .pipe-icon {
    background: #5FFBA815;
    border-color: var(--accent);
}
@keyframes pulse-ring {
    0%,100% { box-shadow: 0 0 8px #5FFBA840; }
    50%      { box-shadow: 0 0 24px #5FFBA870; }
}
.pipe-label {
    margin-top: .55rem;
    font-family: 'Space Mono', monospace;
    font-size: .62rem;
    text-transform: uppercase;
    letter-spacing: .1em;
    color: var(--text-dim);
    text-align: center;
    line-height: 1.4;
}
.pipe-step.active .pipe-label  { color: var(--accent); }
.pipe-step.done  .pipe-label   { color: var(--text); }

/* ── Result panels ── */
.result-panel {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    margin-bottom: 1.2rem;
    overflow: hidden;
    transition: border-color .3s;
}
.result-panel:hover { border-color: #2E3548; }

.panel-header {
    display: flex;
    align-items: center;
    gap: .75rem;
    padding: 1rem 1.3rem;
    border-bottom: 1px solid var(--border);
    cursor: pointer;
}
.panel-icon { font-size: 1.1rem; }
.panel-title {
    font-family: 'Space Mono', monospace;
    font-size: .75rem;
    letter-spacing: .1em;
    text-transform: uppercase;
    color: var(--text);
    flex: 1;
}
.panel-tag {
    font-family: 'Space Mono', monospace;
    font-size: .62rem;
    padding: .2rem .65rem;
    border-radius: 4px;
    letter-spacing: .06em;
}
.tag-search  { background:#5FFBA812; color: var(--accent);  border:1px solid #5FFBA830; }
.tag-scrape  { background:#FFD16612; color: var(--accent3); border:1px solid #FFD16630; }
.tag-report  { background:#A78BFA12; color: #A78BFA;        border:1px solid #A78BFA30; }
.tag-critic  { background:#FF6B6B12; color: var(--accent2); border:1px solid #FF6B6B30; }

.panel-body {
    padding: 1.2rem 1.5rem;
    font-size: .9rem;
    line-height: 1.75;
    color: var(--text-dim);
    white-space: pre-wrap;
    word-break: break-word;
    max-height: 420px;
    overflow-y: auto;
}
.panel-body::-webkit-scrollbar { width: 4px; }
.panel-body::-webkit-scrollbar-thumb { background: var(--border); border-radius: 4px; }

/* ── Status bar ── */
.status-bar {
    display: flex;
    align-items: center;
    gap: .75rem;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: .8rem 1.2rem;
    margin-bottom: 1.8rem;
    font-family: 'Space Mono', monospace;
    font-size: .75rem;
    color: var(--text-dim);
}
.status-dot {
    width: 8px; height: 8px;
    border-radius: 50%;
    background: var(--accent);
    animation: blink 1.1s ease-in-out infinite;
    flex-shrink: 0;
}
@keyframes blink {
    0%,100% { opacity: 1; }
    50%      { opacity: .2; }
}
.status-dot.idle   { background: var(--muted); animation: none; }
.status-dot.done   { background: var(--accent); animation: none; }
.status-dot.error  { background: var(--accent2); animation: none; }

/* ── Metric cards ── */
.metrics-row {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 1rem;
    margin-bottom: 2rem;
}
.metric-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.1rem 1.3rem;
    text-align: center;
}
.metric-value {
    font-family: 'DM Serif Display', serif;
    font-size: 2rem;
    background: linear-gradient(135deg, var(--accent), #A78BFA);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1;
    margin-bottom: .25rem;
}
.metric-label {
    font-family: 'Space Mono', monospace;
    font-size: .62rem;
    text-transform: uppercase;
    letter-spacing: .1em;
    color: var(--text-dim);
}

/* ── Streamlit expander ── */
details > summary {
    background: transparent !important;
    color: var(--text-dim) !important;
    font-family: 'Space Mono', monospace !important;
    font-size: .72rem !important;
    letter-spacing: .1em !important;
}

/* ── Scrollbar global ── */
* { scrollbar-width: thin; scrollbar-color: var(--border) transparent; }

/* ── Tooltip-like helper text ── */
.helper {
    font-size: .78rem;
    color: var(--text-dim);
    margin-top: .4rem;
    font-style: italic;
}

/* ── Footer ── */
.footer {
    text-align: center;
    margin-top: 3rem;
    padding-top: 1.5rem;
    border-top: 1px solid var(--border);
    font-family: 'Space Mono', monospace;
    font-size: .65rem;
    color: var(--muted);
    letter-spacing: .08em;
}

/* ── Error box ── */
.err-box {
    background: #FF6B6B0D;
    border: 1px solid #FF6B6B30;
    border-radius: 10px;
    padding: 1rem 1.3rem;
    color: var(--accent2);
    font-size: .88rem;
}
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="font-family:'DM Serif Display',serif; font-size:1.4rem;
                background:linear-gradient(135deg,#5FFBA8,#A78BFA);
                -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                margin-bottom:.3rem;">ResearchMind</div>
    <div style="font-family:'Space Mono',monospace;font-size:.62rem;
                color:#4A5568;letter-spacing:.1em;text-transform:uppercase;
                margin-bottom:1.2rem;">Multi-Agent Research System</div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("**Pipeline Overview**")
    st.markdown("""
- 🔍 **Search Agent** — queries the web for recent, reliable information
- 🕷️ **Scraper Agent** — picks the best URL and deep-scrapes it via BS4
- ✍️ **Writer Chain** — synthesises a structured research report
- 🧠 **Critic Chain** — reviews and scores the report for quality
    """)

    st.markdown("---")
    st.markdown("**Tips**")
    st.markdown("""
- Be specific for better results  
  _e.g. "GPT-5 architecture 2025"_
- Works best with factual topics
- Results appear step-by-step
    """)

    st.markdown("---")
    with st.expander("⚙️ Advanced settings"):
        show_raw = st.checkbox("Show raw agent output", value=False)
        st.caption("Raw stdout from each agent step will appear below each panel.")

    st.markdown("""
    <div class="footer" style="margin-top:1rem;">
    Built with LangChain · BeautifulSoup4<br>Powered by Anthropic Claude
    </div>
    """, unsafe_allow_html=True)

# ── Hero ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <div class="hero-badge">🔬 &nbsp;Autonomous Research Pipeline</div>
  <div class="hero-title">ResearchMind</div>
  <div class="hero-sub">Four intelligent agents · One comprehensive report</div>
</div>
""", unsafe_allow_html=True)

# ── Topic input ───────────────────────────────────────────────────────────────
st.markdown('<div class="input-card">', unsafe_allow_html=True)
st.markdown('<div class="input-label">🎯 Research Topic</div>', unsafe_allow_html=True)
topic = st.text_input(
    label="topic",
    placeholder="e.g.  Quantum computing breakthroughs in 2025",
    label_visibility="collapsed",
)
st.markdown('<div class="helper">Enter any topic — the pipeline will search, scrape, write, and critique automatically.</div>', unsafe_allow_html=True)
run_btn = st.button("⚡  LAUNCH RESEARCH PIPELINE", use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)

# ── Pipeline visual ───────────────────────────────────────────────────────────
STEPS = [
    ("🔍", "Search\nAgent"),
    ("🕷️", "Scraper\nAgent"),
    ("✍️", "Writer\nChain"),
    ("🧠", "Critic\nChain"),
]

def render_pipeline(active_idx: int = -1, done_set: set = set()):
    cols = st.columns(len(STEPS))
    for i, (icon, label) in enumerate(STEPS):
        cls = "pipe-step"
        if i in done_set:
            cls += " done"
        elif i == active_idx:
            cls += " active"
        with cols[i]:
            st.markdown(f"""
            <div class="{cls}">
              <div class="pipe-icon">{icon}</div>
              <div class="pipe-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)

pipeline_ph = st.empty()
status_ph   = st.empty()

def set_status(msg: str, state: str = "running"):
    dot_class = {"running": "", "done": "done", "error": "error", "idle": "idle"}.get(state, "")
    status_ph.markdown(f"""
    <div class="status-bar">
      <div class="status-dot {dot_class}"></div>
      <span>{msg}</span>
    </div>
    """, unsafe_allow_html=True)

# initial idle render
with pipeline_ph.container():
    render_pipeline()
set_status("Idle · Enter a topic and launch the pipeline", "idle")

# ── Run pipeline ──────────────────────────────────────────────────────────────
if run_btn:
    if not topic.strip():
        st.markdown('<div class="err-box">⚠️ &nbsp;Please enter a research topic before launching.</div>', unsafe_allow_html=True)
        st.stop()

    try:
        from agents import build_reader_agent, build_search_agent, writer_chain, critic_chain
    except ImportError as e:
        st.markdown(f'<div class="err-box">❌ &nbsp;Could not import agents module: <code>{e}</code><br>Make sure <code>agents.py</code> is in the same directory as <code>app.py</code>.</div>', unsafe_allow_html=True)
        st.stop()

    state    = {}
    done_set = set()
    t_start  = time.time()

    # placeholders for result panels
    ph_search = st.empty()
    ph_scrape = st.empty()
    ph_report = st.empty()
    ph_critic = st.empty()
    ph_metrics = st.empty()

    # ── Step 1 · Search Agent ─────────────────────────────────────────────
    with pipeline_ph.container():
        render_pipeline(active_idx=0, done_set=done_set)
    set_status("Step 1 / 4 — Search Agent is querying the web …")

    t1 = time.time()
    buf = io.StringIO()
    with redirect_stdout(buf):
        search_agent  = build_search_agent()
        search_result = search_agent.invoke({
            "messages": [("user", f"Find recent, reliable and detailed information about: {topic}")]
        })
    state['search_results'] = search_result['messages'][-1].content
    t1_elapsed = round(time.time() - t1, 1)
    done_set.add(0)

    raw1 = buf.getvalue()
    ph_search.markdown(f"""
    <div class="result-panel">
      <div class="panel-header">
        <span class="panel-icon">🔍</span>
        <span class="panel-title">Search Agent · Results</span>
        <span class="panel-tag tag-search">STEP 1 · {t1_elapsed}s</span>
      </div>
      <div class="panel-body">{str(state['search_results'][:3000])}</div>
    </div>
    """, unsafe_allow_html=True)
    if show_raw and raw1.strip():
        with st.expander("Raw stdout — Search Agent"):
            st.code(raw1, language="text")

    # ── Step 2 · Reader / Scraper Agent ──────────────────────────────────
    with pipeline_ph.container():
        render_pipeline(active_idx=1, done_set=done_set)
    set_status("Step 2 / 4 — Scraper Agent is deep-reading top URLs …")

    t2 = time.time()
    buf = io.StringIO()
    with redirect_stdout(buf):
        reader_agent  = build_reader_agent()
        reader_result = reader_agent.invoke({
            "messages": [("user",
                f"Based on the following search results about '{topic}', "
                f"pick the most relevant URL and scrape it for deeper content.\n\n"
                f"Search Results:\n{state['search_results'][:800]}"
            )]
        })
    state['scraped_content'] = reader_result['messages'][-1].content
    t2_elapsed = round(time.time() - t2, 1)
    done_set.add(1)

    raw2 = buf.getvalue()
    ph_scrape.markdown(f"""
    <div class="result-panel">
      <div class="panel-header">
        <span class="panel-icon">🕷️</span>
        <span class="panel-title">Scraper Agent · Extracted Content</span>
        <span class="panel-tag tag-scrape">STEP 2 · {t2_elapsed}s</span>
      </div>
      <div class="panel-body">{str(state['scraped_content'][:3000])}</div>
    </div>
    """, unsafe_allow_html=True)
    if show_raw and raw2.strip():
        with st.expander("Raw stdout — Scraper Agent"):
            st.code(raw2, language="text")

    # ── Step 3 · Writer Chain ─────────────────────────────────────────────
    with pipeline_ph.container():
        render_pipeline(active_idx=2, done_set=done_set)
    set_status("Step 3 / 4 — Writer Chain is drafting the report …")

    t3 = time.time()
    research_combined = (
        f"SEARCH RESULTS:\n{state['search_results']}\n\n"
        f"DETAILED SCRAPED CONTENT:\n{state['scraped_content']}"
    )
    buf = io.StringIO()
    with redirect_stdout(buf):
        state['report'] = writer_chain.invoke({
            'topic': topic,
            'research': research_combined
        })
    t3_elapsed = round(time.time() - t3, 1)
    done_set.add(2)

    raw3 = buf.getvalue()
    ph_report.markdown(f"""
    <div class="result-panel">
      <div class="panel-header">
        <span class="panel-icon">✍️</span>
        <span class="panel-title">Writer Chain · Research Report</span>
        <span class="panel-tag tag-report">STEP 3 · {t3_elapsed}s</span>
      </div>
      <div class="panel-body">{str(state['report'])}</div>
    </div>
    """, unsafe_allow_html=True)
    if show_raw and raw3.strip():
        with st.expander("Raw stdout — Writer Chain"):
            st.code(raw3, language="text")

    # ── Step 4 · Critic Chain ─────────────────────────────────────────────
    with pipeline_ph.container():
        render_pipeline(active_idx=3, done_set=done_set)
    set_status("Step 4 / 4 — Critic Chain is reviewing the report …")

    t4 = time.time()
    buf = io.StringIO()
    with redirect_stdout(buf):
        state['feedback'] = critic_chain.invoke({'report': state['report']})
    t4_elapsed = round(time.time() - t4, 1)
    done_set.add(3)

    raw4 = buf.getvalue()
    ph_critic.markdown(f"""
    <div class="result-panel">
      <div class="panel-header">
        <span class="panel-icon">🧠</span>
        <span class="panel-title">Critic Chain · Quality Review</span>
        <span class="panel-tag tag-critic">STEP 4 · {t4_elapsed}s</span>
      </div>
      <div class="panel-body">{str(state['feedback'])}</div>
    </div>
    """, unsafe_allow_html=True)
    if show_raw and raw4.strip():
        with st.expander("Raw stdout — Critic Chain"):
            st.code(raw4, language="text")

    # ── Final state ───────────────────────────────────────────────────────
    with pipeline_ph.container():
        render_pipeline(active_idx=-1, done_set=done_set)

    total_elapsed = round(time.time() - t_start, 1)
    set_status(f"✅  Pipeline complete — finished in {total_elapsed}s", "done")

    # ── Metrics ───────────────────────────────────────────────────────────
    search_words  = len(str(state.get('search_results', '')).split())
    scraped_words = len(str(state.get('scraped_content', '')).split())
    report_words  = len(str(state.get('report', '')).split())

    ph_metrics.markdown(f"""
    <div class="metrics-row">
      <div class="metric-card">
        <div class="metric-value">{search_words:,}</div>
        <div class="metric-label">Search Words</div>
      </div>
      <div class="metric-card">
        <div class="metric-value">{scraped_words:,}</div>
        <div class="metric-label">Scraped Words</div>
      </div>
      <div class="metric-card">
        <div class="metric-value">{total_elapsed}s</div>
        <div class="metric-label">Total Runtime</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Download buttons ──────────────────────────────────────────────────
    st.markdown("---")
    st.markdown('<div style="font-family:\'Space Mono\',monospace;font-size:.72rem;letter-spacing:.1em;text-transform:uppercase;color:#5FFBA8;margin-bottom:.8rem;">📥 Export Results</div>', unsafe_allow_html=True)

    full_output = f"""RESEARCHMIND — FULL PIPELINE OUTPUT
Topic: {topic}
Generated in: {total_elapsed}s
{"="*60}

SEARCH RESULTS
{"-"*60}
{str(state['search_results'])}

SCRAPED CONTENT
{"-"*60}
{str(state['scraped_content'])}

RESEARCH REPORT
{"-"*60}
{str(state['report'])}

CRITIC FEEDBACK
{"-"*60}
{str(state['feedback'])}
"""
    c1, c2 = st.columns(2)
    with c1:
        st.download_button(
            label="⬇️  Download Full Report (.txt)",
            data=full_output,
            file_name=f"research_{topic[:30].replace(' ','_')}.txt",
            mime="text/plain",
            use_container_width=True,
        )
    with c2:
        report_str = state['report'] if isinstance(state['report'], str) else str(state['report'])
        st.download_button(
            label="⬇️  Download Report Only (.txt)",
            data=report_str,
            file_name=f"report_{topic[:30].replace(' ','_')}.txt",
            mime="text/plain",
            use_container_width=True,
        )

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="footer">
  ResearchMind · Multi-Agent AI Research System &nbsp;·&nbsp;
  Search Agent + Scraper Agent + Writer Chain + Critic Chain
</div>
""", unsafe_allow_html=True)