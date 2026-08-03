import React, { useState, useEffect, useRef } from 'react';
import api from './api/axios';

export default function App() {
  // ── CORE PIPELINE STATES ──
  const [sessions, setSessions] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [topic, setTopic] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // ── UI TOGGLE & RESPONSIVE STATES ──
  const [isSidebarOpen, setIsSidebarOpen] = useState(window.innerWidth >= 1024);
  const [isMobile, setIsMobile] = useState(window.innerWidth < 1024);
  const [openPanels, setOpenPanels] = useState({
    search: true,
    scrape: true,
    report: true,
    critic: true,
  });

  useEffect(() => {
    const handleResize = () => {
      const mobile = window.innerWidth < 1024;
      setIsMobile(mobile);
    };
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  const selectSession = (s) => {
    setActiveSession(s);
    if (isMobile) {
      setIsSidebarOpen(false);
    }
  };

  const togglePanel = (key) => {
    setOpenPanels(prev => ({ ...prev, [key]: !prev[key] }));
  };

  const toggleAllPanels = (isOpen) => {
    setOpenPanels({
      search: isOpen,
      scrape: isOpen,
      report: isOpen,
      critic: isOpen,
    });
  };

  const pollingRef = useRef(null);



  // Fetch session history on initial load
  useEffect(() => {
    fetchSessions();
  }, []);

  // Poll active session if it is running or pending
  useEffect(() => {
    if (activeSession && (activeSession.status === 'pending' || activeSession.status === 'running')) {
      startPolling(activeSession.id);
    } else {
      stopPolling();
    }
  }, [activeSession?.id, activeSession?.status]);

  // ── CORE PIPELINE LOGIC ──


  const fetchSessions = async () => {
    try {
      const response = await api.get('/api/research');
      setSessions(response.data);
    } catch (err) {
      console.error(err);
      setError('Could not retrieve history. Check backend status.');
    }
  };

  const startPolling = (sessionId) => {
    stopPolling();
    pollingRef.current = setInterval(async () => {
      try {
        const response = await api.get(`/api/research/${sessionId}`);
        const data = response.data;

        setActiveSession(data);
        setSessions(prev => prev.map(s => s.id === sessionId ? data : s));

        if (data.status === 'completed' || data.status === 'failed') {
          stopPolling();
          fetchSessions();
        }
      } catch (err) {
        console.error('Polling error:', err);
        stopPolling();
      }
    }, 1500);
  };

  const stopPolling = () => {
    if (pollingRef.current) {
      clearInterval(pollingRef.current);
      pollingRef.current = null;
    }
  };

  const launchPipeline = async (e) => {
    e.preventDefault();
    if (!topic.trim()) {
      setError('Please enter a research topic first.');
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const response = await api.post('/api/research', { topic });
      const data = response.data;

      setTopic('');
      await fetchSessions();

      const newSessionResp = await api.get(`/api/research/${data.session_id}`);
      setActiveSession(newSessionResp.data);
    } catch (err) {
      setError('Error launching research. Ensure uvicorn is running.');
    } finally {
      setLoading(false);
    }
  };

  const deleteSession = async (e, sessionId) => {
    e.stopPropagation();
    if (!confirm('Are you sure you want to delete this research session?')) return;

    try {
      await api.delete(`/api/research/${sessionId}`);

      if (activeSession?.id === sessionId) {
        setActiveSession(null);
      }

      fetchSessions();
    } catch (err) {
      alert('Could not delete session.');
    }
  };

  // Helper: word counter
  const countWords = (text) => {
    if (!text) return 0;
    return text.trim().split(/\s+/).filter(Boolean).length;
  };

  // Helper: Text downloader
  const downloadTxt = (filename, content) => {
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.setAttribute('download', filename);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const getFullOutputText = (session) => {
    if (!session) return '';
    return `RESEARCHMIND — FULL PIPELINE OUTPUT
Topic: ${session.topic}
Status: ${session.status}
Runtime: ${session.elapsed_time}s
Date: ${session.created_at}
============================================================

SEARCH RESULTS
------------------------------------------------------------
${session.search_results || 'No search results compiled.'}

SCRAPED CONTENT
------------------------------------------------------------
${session.scraped_content || 'No scraped web content.'}

RESEARCH REPORT
------------------------------------------------------------
${session.report || 'No report drafted.'}

CRITIC FEEDBACK
------------------------------------------------------------
${session.feedback || 'No critic feedback.'}
`;
  };

  // Simple custom Markdown parser with Table and Bold parsing capabilities
  const renderMarkdown = (text) => {
    if (!text) return 'Waiting for generation...';

    const lines = text.split('\n');
    const elements = [];
    let inTable = false;
    let tableRows = [];

    const parseInlineStyles = (txt) => {
      // Splits by ** to alternate text and bold text
      const parts = txt.split(/\*\*(.*?)\*\*/g);
      return parts.map((part, index) => {
        if (index % 2 === 1) {
          return <strong key={index} style={{ color: '#E2E8F0', fontWeight: 'bold' }}>{part}</strong>;
        }
        return part;
      });
    };

    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      const trimmed = line.trim();

      // Check if line is part of a markdown table
      if (trimmed.startsWith('|')) {
        inTable = true;
        // Skip separator line e.g. |---|---|
        if (trimmed.includes('---')) {
          continue;
        }
        // Parse row columns
        const cols = line.split('|').map(c => c.trim()).filter((c, idx, arr) => idx > 0 && idx < arr.length - 1);
        tableRows.push(cols);
        continue;
      } else {
        // If we were in a table and the table ended, render the table
        if (inTable && tableRows.length > 0) {
          const headers = tableRows[0];
          const body = tableRows.slice(1);
          elements.push(
            <div key={`table-${i}`} style={{ overflowX: 'auto', margin: '1.5rem 0' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', border: '1px solid var(--border)', fontSize: '0.85rem' }}>
                <thead>
                  <tr style={{ background: 'rgba(30, 34, 48, 0.4)', borderBottom: '2px solid var(--border)' }}>
                    {headers.map((h, idx) => (
                      <th key={idx} style={{ padding: '0.75rem 1rem', textAlign: 'left', fontWeight: 'bold', fontFamily: 'Space Mono, monospace', color: 'var(--accent)' }}>
                        {parseInlineStyles(h)}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {body.map((row, rIdx) => (
                    <tr key={rIdx} style={{ borderBottom: '1px solid var(--border)' }}>
                      {row.map((cell, cIdx) => (
                        <td key={cIdx} style={{ padding: '0.75rem 1rem', color: 'var(--text-dim)' }}>
                          {parseInlineStyles(cell)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          );
          tableRows = [];
          inTable = false;
        }
      }

      // Parse standard headers and elements
      if (trimmed.startsWith('### ')) {
        elements.push(<h4 key={i} style={{ marginTop: '1.5rem', marginBottom: '0.4rem', color: '#E2E8F0', fontSize: '0.95rem', fontFamily: 'Space Mono, monospace' }}>{parseInlineStyles(trimmed.slice(4))}</h4>);
      } else if (trimmed.startsWith('## ')) {
        elements.push(<h3 key={i} style={{ marginTop: '2rem', marginBottom: '0.6rem', color: '#E2E8F0', fontFamily: 'DM Serif Display, serif', fontSize: '1.3rem' }}>{parseInlineStyles(trimmed.slice(3))}</h3>);
      } else if (trimmed.startsWith('# ')) {
        elements.push(<h2 key={i} style={{ marginTop: '2.5rem', marginBottom: '0.8rem', color: 'var(--accent)', fontFamily: 'DM Serif Display, serif', fontSize: '1.6rem' }}>{parseInlineStyles(trimmed.slice(2))}</h2>);
      } else if (trimmed.startsWith('- ')) {
        elements.push(<li key={i} style={{ marginLeft: '1.2rem', marginBottom: '0.35rem', listStyleType: 'square', color: 'var(--text-dim)' }}>{parseInlineStyles(trimmed.slice(2))}</li>);
      } else if (trimmed.startsWith('[ ]') || trimmed.startsWith('[x]')) {
        const checked = trimmed.startsWith('[x]');
        elements.push(
          <div key={i} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', margin: '0.3rem 0', color: 'var(--text-dim)' }}>
            <input type="checkbox" checked={checked} readOnly style={{ accentColor: 'var(--accent)' }} />
            <span>{parseInlineStyles(trimmed.slice(3))}</span>
          </div>
        );
      } else if (trimmed === '') {
        elements.push(<div key={i} style={{ height: '0.5rem' }} />);
      } else {
        elements.push(<p key={i} style={{ marginBottom: '0.5rem', color: 'var(--text-dim)', lineHeight: '1.7' }}>{parseInlineStyles(line)}</p>);
      }
    }

    // Final clean-up check if text ends while we are in a table
    if (inTable && tableRows.length > 0) {
      const headers = tableRows[0];
      const body = tableRows.slice(1);
      elements.push(
        <div key="table-end" style={{ overflowX: 'auto', margin: '1.5rem 0' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', border: '1px solid var(--border)', fontSize: '0.85rem' }}>
            <thead>
              <tr style={{ background: 'rgba(30, 34, 48, 0.4)', borderBottom: '2px solid var(--border)' }}>
                {headers.map((h, idx) => (
                  <th key={idx} style={{ padding: '0.75rem 1rem', textAlign: 'left', fontWeight: 'bold', fontFamily: 'Space Mono, monospace', color: 'var(--accent)' }}>
                    {parseInlineStyles(h)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {body.map((row, rIdx) => (
                <tr key={rIdx} style={{ borderBottom: '1px solid var(--border)' }}>
                  {row.map((cell, cIdx) => (
                    <td key={cIdx} style={{ padding: '0.75rem 1rem', color: 'var(--text-dim)' }}>
                      {parseInlineStyles(cell)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
    }

    return elements;
  };

  // Status message selector
  const getStatusMessage = (session) => {
    if (!session) return 'Idle · Enter a topic and launch the pipeline';
    switch (session.status) {
      case 'pending': return 'Step 1 / 4 — Initiating multi-agent research pipeline...';
      case 'running':
        if (session.current_step === 1) return 'Step 1 / 4 — Search Agent is active, querying the web...';
        if (session.current_step === 2) return 'Step 2 / 4 — Scraper Agent is active, extracting clean URLs...';
        if (session.current_step === 3) return 'Step 3 / 4 — Writer Chain is active, synthesizing report...';
        if (session.current_step === 4) return 'Step 4 / 4 — Critic Chain is active, scoring and auditing...';
        return 'Running multi-agent chains...';
      case 'completed': return `✅ Pipeline complete — finished in ${session.elapsed_time}s`;
      case 'failed': return '❌ Pipeline execution failed';
      default: return 'Idle';
    }
  };

  // ── RENDER RESEARCH DASHBOARD ──
  return (
    <div className={`app-container ${!isSidebarOpen ? 'sidebar-closed' : ''}`}>
      {/* Mobile Sidebar Overlay Backdrop */}
      {isMobile && isSidebarOpen && (
        <div 
          className="sidebar-backdrop" 
          onClick={() => setIsSidebarOpen(false)} 
          title="Close sidebar"
        />
      )}

      {/* Sidebar Navigation */}
      <aside className={`sidebar ${!isSidebarOpen ? 'collapsed' : ''}`}>
        <div className="sidebar-header">
          <div>
            <div className="sidebar-title">ResearchMind</div>
            <div className="sidebar-subtitle">Multi-Agent Full Stack</div>
          </div>
          <button 
            className="sidebar-toggle-btn" 
            onClick={() => setIsSidebarOpen(false)}
            title="Collapse Sidebar"
          >
            ◀
          </button>
        </div>

        <div className="sidebar-content">
          <span className="sidebar-section-title">Research History</span>
          <div className="history-list">
            {sessions.length === 0 ? (
              <div className="empty-history">No past runs found.</div>
            ) : (
              sessions.map((s) => (
                <div
                  key={s.id}
                  className={`history-item ${activeSession?.id === s.id ? 'active' : ''}`}
                  onClick={() => selectSession(s)}
                >

                  <div className="history-item-details">
                    <div className="history-item-topic" title={s.topic}>{s.topic}</div>
                    <div className="history-item-meta">
                      <span>{s.status === 'completed' ? 'Done' : s.status === 'running' ? 'Running' : s.status}</span>
                      <span>•</span>
                      <span>{new Date(s.created_at).toLocaleDateString()}</span>
                    </div>
                  </div>
                  <button
                    className="delete-btn"
                    title="Delete research"
                    onClick={(e) => deleteSession(e, s.id)}
                  >
                    🗑️
                  </button>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="sidebar-footer">
          <div className="sidebar-subtitle" style={{ textAlign: 'center' }}>ResearchMind Console</div>
        </div>
      </aside>

      {/* Main Research Console */}
      <main className="main-content">
        {!isSidebarOpen && (
          <button 
            className="sidebar-floating-toggle" 
            onClick={() => setIsSidebarOpen(true)}
            title="Expand History Sidebar"
          >
            ☰ History
          </button>
        )}

        <div className="content-container">

          {/* Header */}
          <header className="hero">
            <div className="hero-badge">🔬 &nbsp;Autonomous Research Pipeline</div>
            <h1 className="hero-title">ResearchMind</h1>
            <p className="hero-sub">Four intelligent agents · React + FastAPI Full-Stack Console</p>
          </header>

          {/* Error Message Box */}
          {error && <div className="error-box">⚠️ &nbsp;{error}</div>}

          {/* Topic Card */}
          <div className="input-card">
            <div className="input-label">🎯 Research Topic</div>
            <form onSubmit={launchPipeline} className="input-row">
              <input
                type="text"
                className="topic-input"
                placeholder="e.g. Quantum computing breakthroughs in 2025"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                disabled={loading || (activeSession && (activeSession.status === 'pending' || activeSession.status === 'running'))}
              />
              <button
                type="submit"
                className="launch-btn"
                disabled={loading || (activeSession && (activeSession.status === 'pending' || activeSession.status === 'running'))}
              >
                ⚡ {loading ? 'Launching...' : 'Launch Pipeline'}
              </button>
            </form>
            <p className="helper-text">Enter any factual query. The pipeline will search, scrape, write, and critique automatically.</p>
          </div>

          {/* Timeline Progress */}
          <div className="pipeline">
            <div className={`pipe-step 
              ${activeSession && activeSession.current_step === 1 ? 'active' : ''} 
              ${activeSession && activeSession.current_step > 1 ? 'done' : ''}`}
            >
              <div className="pipe-icon">🔍</div>
              <div className="pipe-label">Search{"\n"}Agent</div>
            </div>

            <div className={`pipe-step 
              ${activeSession && activeSession.current_step === 2 ? 'active' : ''} 
              ${activeSession && activeSession.current_step > 2 ? 'done' : ''}`}
            >
              <div className="pipe-icon">🕷️</div>
              <div className="pipe-label">Scraper{"\n"}Agent</div>
            </div>

            <div className={`pipe-step 
              ${activeSession && activeSession.current_step === 3 ? 'active' : ''} 
              ${activeSession && activeSession.current_step > 3 ? 'done' : ''}`}
            >
              <div className="pipe-icon">✍️</div>
              <div className="pipe-label">Writer{"\n"}Chain</div>
            </div>

            <div className={`pipe-step 
              ${activeSession && activeSession.current_step === 4 ? 'active' : ''} 
              ${activeSession && activeSession.current_step > 4 ? 'done' : ''}`}
            >
              <div className="pipe-icon">🧠</div>
              <div className="pipe-label">Critic{"\n"}Chain</div>
            </div>
          </div>

          {/* Status Bar */}
          <div className="status-bar">
            <div className={`status-dot 
              ${activeSession && (activeSession.status === 'running' || activeSession.status === 'pending') ? 'running' : ''}
              ${!activeSession ? 'idle' : ''}
              ${activeSession && activeSession.status === 'failed' ? 'failed' : ''}`}
            />
            <span>{getStatusMessage(activeSession)}</span>
          </div>

          {/* Result Cards Header Controls & Panels */}
          {activeSession && (
            <>
              <div className="panel-controls-bar">
                <span className="panel-controls-title">Agent Outputs</span>
                <div className="panel-controls-buttons">
                  <button className="panel-control-btn" onClick={() => toggleAllPanels(true)}>Expand All</button>
                  <button className="panel-control-btn" onClick={() => toggleAllPanels(false)}>Collapse All</button>
                </div>
              </div>

              {activeSession.search_results && (
                <div className={`result-panel ${!openPanels.search ? 'closed' : ''}`}>
                  <div className="panel-header clickable" onClick={() => togglePanel('search')}>
                    <span className="panel-icon">🔍</span>
                    <span className="panel-title">Search Agent · Raw Results</span>
                    <span className="panel-tag tag-search">STEP 1</span>
                    <span className="panel-chevron">{openPanels.search ? '▲' : '▼'}</span>
                  </div>
                  {openPanels.search && <div className="panel-body">{activeSession.search_results}</div>}
                </div>
              )}

              {activeSession.scraped_content && (
                <div className={`result-panel ${!openPanels.scrape ? 'closed' : ''}`}>
                  <div className="panel-header clickable" onClick={() => togglePanel('scrape')}>
                    <span className="panel-icon">🕷️</span>
                    <span className="panel-title">Scraper Agent · Extracted Content</span>
                    <span className="panel-tag tag-scrape">STEP 2</span>
                    <span className="panel-chevron">{openPanels.scrape ? '▲' : '▼'}</span>
                  </div>
                  {openPanels.scrape && <div className="panel-body">{activeSession.scraped_content}</div>}
                </div>
              )}

              {activeSession.report && (
                <div className={`result-panel ${!openPanels.report ? 'closed' : ''}`}>
                  <div className="panel-header clickable" onClick={() => togglePanel('report')}>
                    <span className="panel-icon">✍️</span>
                    <span className="panel-title">Writer Chain · Research Report</span>
                    <span className="panel-tag tag-report">STEP 3</span>
                    <span className="panel-chevron">{openPanels.report ? '▲' : '▼'}</span>
                  </div>
                  {openPanels.report && <div className="panel-body markdown">{renderMarkdown(activeSession.report)}</div>}
                </div>
              )}

              {activeSession.feedback && (
                <div className={`result-panel ${!openPanels.critic ? 'closed' : ''}`}>
                  <div className="panel-header clickable" onClick={() => togglePanel('critic')}>
                    <span className="panel-icon">🧠</span>
                    <span className="panel-title">Critic Chain · Quality Audit</span>
                    <span className="panel-tag tag-critic">STEP 4</span>
                    <span className="panel-chevron">{openPanels.critic ? '▲' : '▼'}</span>
                  </div>
                  {openPanels.critic && <div className="panel-body">{activeSession.feedback}</div>}
                </div>
              )}

              {activeSession.status === 'completed' && (
                <div className="metrics-row">
                  <div className="metric-card">
                    <div className="metric-value">{countWords(activeSession.search_results).toLocaleString()}</div>
                    <div className="metric-label">Search Words</div>
                  </div>
                  <div className="metric-card">
                    <div className="metric-value">{countWords(activeSession.scraped_content).toLocaleString()}</div>
                    <div className="metric-label">Scraped Words</div>
                  </div>
                  <div className="metric-card">
                    <div className="metric-value">{activeSession.elapsed_time}s</div>
                    <div className="metric-label">Runtime Speed</div>
                  </div>
                </div>
              )}

              {/* Exports */}
              <div className="export-section">
                <div className="export-title">📥 Export Compiled Outputs</div>
                <div className="export-row">
                  <button
                    className="download-btn"
                    onClick={() => downloadTxt(`full_research_${activeSession.id}.txt`, getFullOutputText(activeSession))}
                  >
                    ⬇️ Download Full Log (.txt)
                  </button>
                  {activeSession.report && (
                    <button
                      className="download-btn"
                      onClick={() => downloadTxt(`research_report_${activeSession.id}.txt`, activeSession.report)}
                    >
                      ⬇️ Download Report Only (.txt)
                    </button>
                  )}
                </div>
              </div>
            </>
          )}

          <footer className="footer">
            ResearchMind · Multi-Agent AI Research System Console
          </footer>

        </div>
      </main>
    </div>
  );
}
