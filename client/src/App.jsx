import React, { useState, useEffect, useRef } from 'react';

export default function App() {
  // ── AUTHENTICATION STATES ──
  const [token, setToken] = useState(localStorage.getItem('token') || '');
  const [user, setUser] = useState(null);
  const [isLoginView, setIsLoginView] = useState(true);
  const [authEmail, setAuthEmail] = useState('');
  const [authPassword, setAuthPassword] = useState('');
  const [authLoading, setAuthLoading] = useState(false);

  // ── CORE PIPELINE STATES ──
  const [sessions, setSessions] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [topic, setTopic] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  
  const pollingRef = useRef(null);

  // Verify and fetch profile on token change
  useEffect(() => {
    if (token) {
      localStorage.setItem('token', token);
      fetchUserProfile();
    } else {
      localStorage.removeItem('token');
      setUser(null);
      setSessions([]);
      setActiveSession(null);
      stopPolling();
    }
  }, [token]);

  // Trigger loading sessions once user is successfully authenticated
  useEffect(() => {
    if (user) {
      fetchSessions();
    }
  }, [user]);

  // Poll active session if it is running or pending
  useEffect(() => {
    if (activeSession && (activeSession.status === 'pending' || activeSession.status === 'running')) {
      startPolling(activeSession.id);
    } else {
      stopPolling();
    }
  }, [activeSession?.id, activeSession?.status]);

  // ── AUTH LOGIC ──

  const fetchUserProfile = async () => {
    try {
      const response = await fetch('/api/auth/me', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (!response.ok) {
        // Token has likely expired or is invalid
        handleLogout();
        return;
      }
      const data = await response.json();
      setUser(data);
    } catch (err) {
      console.error(err);
      setError('Could not connect to the auth server.');
    }
  };

  const handleAuthSubmit = async (e) => {
    e.preventDefault();
    if (!authEmail.trim() || !authPassword.trim()) {
      setError('Please provide both an email and password.');
      return;
    }

    setAuthLoading(true);
    setError(null);

    try {
      if (isLoginView) {
        // --- LOGIN: FastAPI OAuth2 expects URL-encoded form data ---
        const params = new URLSearchParams();
        params.append('username', authEmail);
        params.append('password', authPassword);

        const response = await fetch('/api/auth/login', {
          method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
          body: params
        });

        if (!response.ok) {
          const errData = await response.json();
          throw new Error(errData.detail || 'Incorrect credentials');
        }

        const data = await response.json();
        setToken(data.access_token);
        setAuthEmail('');
        setAuthPassword('');
      } else {
        // --- SIGN UP: Expects standard JSON payload ---
        const response = await fetch('/api/auth/signup', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: authEmail, password: authPassword })
        });

        if (!response.ok) {
          const errData = await response.json();
          throw new Error(errData.detail || 'Registration failed');
        }

        // Automatic Login after successful Sign Up
        const loginParams = new URLSearchParams();
        loginParams.append('username', authEmail);
        loginParams.append('password', authPassword);

        const loginResponse = await fetch('/api/auth/login', {
          method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
          body: loginParams
        });

        if (loginResponse.ok) {
          const loginData = await loginResponse.json();
          setToken(loginData.access_token);
          setAuthEmail('');
          setAuthPassword('');
        } else {
          setIsLoginView(true);
          setError('Sign up completed successfully! Please log in.');
        }
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = () => {
    setToken('');
    setUser(null);
    setSessions([]);
    setActiveSession(null);
    setTopic('');
    setAuthEmail('');
    setAuthPassword('');
    stopPolling();
  };

  // ── CORE PIPELINE LOGIC ──

  const fetchSessions = async () => {
    try {
      const response = await fetch('/api/research', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (!response.ok) throw new Error('Failed to load history');
      const data = await response.json();
      setSessions(data);
    } catch (err) {
      console.error(err);
      setError('Could not retrieve history. Check backend status.');
    }
  };

  const startPolling = (sessionId) => {
    stopPolling();
    pollingRef.current = setInterval(async () => {
      try {
        const response = await fetch(`/api/research/${sessionId}`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (!response.ok) throw new Error('Failed to poll session');
        const data = await response.json();
        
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
      const response = await fetch('/api/research', {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ topic })
      });
      
      if (!response.ok) throw new Error('Failed to trigger research');
      const data = await response.json();
      
      setTopic('');
      await fetchSessions();
      
      const newSessionResp = await fetch(`/api/research/${data.session_id}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (newSessionResp.ok) {
        const newSession = await newSessionResp.json();
        setActiveSession(newSession);
      }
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
      const response = await fetch(`/api/research/${sessionId}`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (!response.ok) throw new Error('Failed to delete');
      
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

  // ── RENDER AUTH LANDING WEBPAGE IF NOT LOGGED IN ──
  if (!token || !user) {
    return (
      <div className="auth-landing-container">
        {/* Navigation Header */}
        <nav className="landing-nav">
          <div className="nav-brand">🔬 ResearchMind</div>
          <div className="nav-links">
            <span className={`nav-link ${isLoginView ? 'highlight' : ''}`} onClick={() => setIsLoginView(true)}>Login</span>
            <span className={`nav-link ${!isLoginView ? 'highlight' : ''}`} onClick={() => setIsLoginView(false)}>Sign Up</span>
          </div>
        </nav>

        <div className="landing-grid">
          {/* Left Column: Product Showcase */}
          <div className="landing-hero-col">
            <div className="hero-badge">🔬 Autonomous Multi-Agent AI</div>
            <h1 className="landing-hero-title">
              Deep web research, <br />
              <span>automated by agents.</span>
            </h1>
            <p className="landing-hero-sub">
              ResearchMind coordinates autonomous AI agents to search, scrape, write, and audit comprehensive academic and technical reports in seconds.
            </p>

            {/* Feature Cards Grid */}
            <div className="landing-features-grid">
              <div className="landing-feature-card">
                <div className="feature-card-icon">🔍</div>
                <div className="feature-card-content">
                  <div className="feature-card-title">Search Agent</div>
                  <div className="feature-card-desc">Queries the web for live, reliable facts and structured resources.</div>
                </div>
              </div>

              <div className="landing-feature-card">
                <div className="feature-card-icon">🕷️</div>
                <div className="feature-card-content">
                  <div className="feature-card-title">Scraper Agent</div>
                  <div className="feature-card-desc">Decomposes and scrapes full-text body content from target URLs.</div>
                </div>
              </div>

              <div className="landing-feature-card">
                <div className="feature-card-icon">✍️</div>
                <div className="feature-card-content">
                  <div className="feature-card-title">Writer Chain</div>
                  <div className="feature-card-desc">Drafts highly structured, executive reports with citations.</div>
                </div>
              </div>

              <div className="landing-feature-card">
                <div className="feature-card-icon">🧠</div>
                <div className="feature-card-content">
                  <div className="feature-card-title">Critic Chain</div>
                  <div className="feature-card-desc">Conducts detailed quality reviews, scorecards, and audits.</div>
                </div>
              </div>
            </div>
          </div>

          {/* Right Column: Floating Auth capsule */}
          <div className="landing-auth-col">
            <div className="auth-card glass-glow">
              <div className="auth-header">
                <h2 className="auth-title-large">{isLoginView ? 'Sign In' : 'Create Account'}</h2>
                <p className="auth-subtitle-large">
                  {isLoginView ? 'Enter your credentials to enter the console' : 'Start running autonomous intelligence research'}
                </p>
              </div>

              {error && <div className="error-box" style={{ marginBottom: '1.2rem' }}>⚠️ &nbsp;{error}</div>}

              <form onSubmit={handleAuthSubmit} className="auth-form">
                <div className="form-group">
                  <label className="form-label">Email Address</label>
                  <input
                    type="email"
                    className="form-input"
                    placeholder="you@example.com"
                    value={authEmail}
                    onChange={(e) => setAuthEmail(e.target.value)}
                    required
                  />
                </div>
                
                <div className="form-group" style={{ marginBottom: '0.5rem' }}>
                  <label className="form-label">Password</label>
                  <input
                    type="password"
                    className="form-input"
                    placeholder="••••••••"
                    value={authPassword}
                    onChange={(e) => setAuthPassword(e.target.value)}
                    required
                  />
                </div>

                <button type="submit" className="auth-btn" disabled={authLoading}>
                  {authLoading ? 'Authorizing...' : isLoginView ? 'Enter Console ➔' : 'Register Account ➔'}
                </button>
              </form>

              <div className="auth-toggle-link">
                {isLoginView ? (
                  <>Don't have an account? <span onClick={() => { setIsLoginView(false); setError(null); }}>Create one free</span></>
                ) : (
                  <>Already registered? <span onClick={() => { setIsLoginView(true); setError(null); }}>Sign in instead</span></>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Glow Radial Orbs */}
        <div className="glow-orb orb-1"></div>
        <div className="glow-orb orb-2"></div>
      </div>
    );
  }

  // ── RENDER PROTECTED RESEARCH DASHBOARD ──
  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <div className="sidebar-title">ResearchMind</div>
          <div className="sidebar-subtitle">Multi-Agent Full Stack</div>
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
                  onClick={() => setActiveSession(s)}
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
          <div className="logout-container">
            <span className="user-email-badge" title={user.email}>👤 {user.email}</span>
            <button className="logout-icon-btn" onClick={handleLogout} title="Sign Out">Log Out ➔</button>
          </div>
        </div>
      </aside>

      {/* Main Research Console */}
      <main className="main-content">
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

          {/* Result Cards */}
          {activeSession && (
            <>
              {activeSession.search_results && (
                <div className="result-panel">
                  <div className="panel-header">
                    <span className="panel-icon">🔍</span>
                    <span className="panel-title">Search Agent · Raw Results</span>
                    <span className="panel-tag tag-search">STEP 1</span>
                  </div>
                  <div className="panel-body">{activeSession.search_results}</div>
                </div>
              )}

              {activeSession.scraped_content && (
                <div className="result-panel">
                  <div className="panel-header">
                    <span className="panel-icon">🕷️</span>
                    <span className="panel-title">Scraper Agent · Extracted Content</span>
                    <span className="panel-tag tag-scrape">STEP 2</span>
                  </div>
                  <div className="panel-body">{activeSession.scraped_content}</div>
                </div>
              )}

              {activeSession.report && (
                <div className="result-panel">
                  <div className="panel-header">
                    <span className="panel-icon">✍️</span>
                    <span className="panel-title">Writer Chain · Research Report</span>
                    <span className="panel-tag tag-report">STEP 3</span>
                  </div>
                  <div className="panel-body markdown">{renderMarkdown(activeSession.report)}</div>
                </div>
              )}

              {activeSession.feedback && (
                <div className="result-panel">
                  <div className="panel-header">
                    <span className="panel-icon">🧠</span>
                    <span className="panel-title">Critic Chain · Quality Audit</span>
                    <span className="panel-tag tag-critic">STEP 4</span>
                  </div>
                  <div className="panel-body">{activeSession.feedback}</div>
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
