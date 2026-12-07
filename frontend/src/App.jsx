import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { 
  Camera, 
  Users, 
  Clock, 
  ShieldCheck, 
  Settings, 
  Activity,
  UserCheck,
  UserX,
  History,
  TrendingUp,
  Hand,
  Layers
} from 'lucide-react';

const API_BASE = "http://127.0.0.1:8000";

function App() {
  const [status, setStatus] = useState({ face: {}, hand: {}, stats: {}, mode: "face" });
  const [logs, setLogs] = useState([]);
  const [activeTab, setActiveTab] = useState("face");
  
  useEffect(() => {
    const fetchData = async () => {
      try {
        const statusRes = await axios.get(`${API_BASE}/api/status`);
        setStatus(statusRes.data);
        
        const logsRes = await axios.get(`${API_BASE}/api/logs`);
        setLogs(logsRes.data);
      } catch (err) {
        console.error("Fetch error:", err);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 1000); // Faster refresh for status
    return () => clearInterval(interval);
  }, []);

  const handleTabChange = async (mode) => {
    setActiveTab(mode);
    try {
      await axios.post(`${API_BASE}/api/mode`, { mode });
    } catch (err) {
      console.error("Error setting mode:", err);
    }
  };

  const totalVisitors = Object.keys(status.stats).length;
  const fingers = status.hand.total || 0;

  return (
    <div className="app-container">
      {/* Sidebar Left: Stats & Status */}
      <aside className="card">
        <div className="logo" style={{ marginBottom: '2rem' }}>
          <ShieldCheck size={32} color="#818cf8" />
          <span>FaceVault AI</span>
        </div>

        <div className="tabs-container">
          <button 
            className={`tab-button ${activeTab === 'face' ? 'active' : ''}`}
            onClick={() => handleTabChange('face')}
          >
            <Users size={18} /> Face
          </button>
          <button 
            className={`tab-button ${activeTab === 'hand' ? 'active' : ''}`}
            onClick={() => handleTabChange('hand')}
          >
            <Hand size={18} /> Hand
          </button>
        </div>

        {activeTab === 'face' ? (
          <>
            <div className="stats-grid" style={{ marginBottom: '2rem' }}>
              <div className="stat-card">
                <div className="stat-value">{totalVisitors}</div>
                <div className="stat-label">Total Users</div>
              </div>
              <div className="stat-card">
                <div className="stat-value">{Object.values(status.stats).filter(s => s.status === "Inside").length}</div>
                <div className="stat-label">Inside</div>
              </div>
            </div>

            <div className="list-container">
              <h3 style={{ fontSize: '1rem', marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <Activity size={18} /> Today's Summary
              </h3>
              {Object.entries(status.stats).map(([name, data]) => (
                <div key={name} className="list-item">
                  <div className="avatar">
                    {name[0].toUpperCase()}
                  </div>
                  <div className="item-info">
                    <div className="item-name">{name}</div>
                    <div className="item-meta">In: {data.in_time} | Count: {data.count}</div>
                  </div>
                  {data.status === "Inside" ? 
                    <UserCheck size={16} color="#22c55e" /> : 
                    <UserX size={16} color="#94a3b8" />
                  }
                </div>
              ))}
              {totalVisitors === 0 && (
                <div style={{ textAlign: 'center', color: '#94a3b8', padding: '2rem' }}>
                  No visitors today
                </div>
              )}
            </div>
          </>
        ) : (
          <>
            <div className="stats-grid" style={{ marginBottom: '2rem' }}>
              <div className="stat-card" style={{ borderColor: fingers > 0 ? 'var(--primary)' : 'var(--border)' }}>
                <div className="stat-value" style={{ color: fingers > 0 ? 'var(--primary)' : 'inherit' }}>{fingers}</div>
                <div className="stat-label">Fingers Up</div>
              </div>
              <div className="stat-card">
                <div className="stat-value">{status.hand.count > 0 ? "YES" : "NO"}</div>
                <div className="stat-label">Hand Detected</div>
              </div>
            </div>

            <div className="list-container">
              <h3 style={{ fontSize: '1rem', marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <Activity size={18} /> Finger Status
              </h3>
              {[0, 1, 2, 3, 4].map((i) => (
                <div key={i} className="list-item" style={{ opacity: status.hand.fingers?.[i] ? 1 : 0.4 }}>
                  <div className="avatar" style={{ background: status.hand.fingers?.[i] ? 'var(--primary)' : '#334155' }}>
                    {i + 1}
                  </div>
                  <div className="item-info">
                    <div className="item-name">{["Thumb", "Index", "Middle", "Ring", "Pinky"][i]}</div>
                    <div className="item-meta">{status.hand.fingers?.[i] ? "Extended" : "Folded"}</div>
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </aside>

      {/* Main Center: Live Feed */}
      <main className="video-section">
        <div className="video-container">
          <div className="video-placeholder" style={{ zIndex: 1 }}>
            <div className="placeholder-icon-container">
              <div className="placeholder-glow"></div>
              {activeTab === 'face' ? (
                <Users className="placeholder-icon" size={64} />
              ) : (
                <Hand className="placeholder-icon" size={64} />
              )}
            </div>
            <div className="placeholder-text">
              <div className="placeholder-title">Live Feed</div>
              <div className="placeholder-subtitle">Initialising {activeTab} sensor...</div>
            </div>
          </div>
          
          <img 
            src={`${API_BASE}/video_feed?t=${activeTab}`} 
            alt="Live Stream" 
            className="video-feed"
            style={{ position: 'relative', zIndex: 2 }}
            onError={(e) => {
              e.target.style.display = 'none';
            }}
          />

          <div className="overlay-badge" style={{ zIndex: 3 }}>
            <div className="pulse"></div>
            LIVE FEED: {activeTab.toUpperCase()}
          </div>
          <div style={{ position: 'absolute', bottom: '1rem', left: '1rem', background: 'rgba(0,0,0,0.6)', padding: '0.5rem 1rem', borderRadius: '0.5rem', backdropFilter: 'blur(4px)', zIndex: 3 }}>
            <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Status:</div>
            <div style={{ fontSize: '1.1rem', fontWeight: 'bold' }}>
              {activeTab === 'face' ? (status.face.name || "Scanning...") : (fingers > 0 ? `${fingers} Fingers` : "No Hand")}
            </div>
          </div>
        </div>

        <div className="card" style={{ flex: 1 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <TrendingUp size={20} /> Analytics
            </h3>
            <button className="avatar" style={{ background: 'transparent', border: '1px solid var(--border)', cursor: 'pointer' }}>
              <Settings size={20} color="#94a3b8" />
            </button>
          </div>
          <div style={{ color: '#94a3b8', fontSize: '0.9rem' }}>
            {activeTab === 'face' 
              ? "System processing frames using LBPH + MediaPipe for face recognition. Automatic enrollment active."
              : "MediaPipe Hand Tracking is active. Detecting finger extension states in real-time."
            }
          </div>
        </div>
      </main>

      {/* Sidebar Right: Recent Logs */}
      <aside className="card">
        {activeTab === 'face' ? (
          <>
            <h3 style={{ fontSize: '1.1rem', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <History size={20} /> Visitor History
            </h3>
            <div className="list-container">
              {logs.map((log) => (
                <div key={log.id} className="list-item" style={{ flexDirection: 'column', alignItems: 'flex-start' }}>
                  <div style={{ display: 'flex', gap: '1rem', width: '100%' }}>
                    <div style={{ width: '60px', height: '60px', borderRadius: '0.5rem', overflow: 'hidden', background: '#000' }}>
                       <img src={`${API_BASE}${log.url}`} alt={log.name} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                    </div>
                    <div className="item-info">
                      <div className="item-name">{log.name}</div>
                      <div className="item-meta" style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                        <Clock size={12} /> {log.time}
                      </div>
                    </div>
                  </div>
                </div>
              ))}
              {logs.length === 0 && (
                <div style={{ textAlign: 'center', color: '#94a3b8', padding: '2rem' }}>
                  No recent logs
                </div>
              )}
            </div>
          </>
        ) : (
          <>
            <h3 style={{ fontSize: '1.1rem', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Hand size={20} /> Hand Controls
            </h3>
            <div style={{ padding: '1rem', background: 'rgba(255,255,255,0.03)', borderRadius: '0.75rem', color: '#94a3b8', fontSize: '0.9rem' }}>
              Use your hand to interact with the system.
              <ul style={{ marginTop: '1rem', paddingLeft: '1.2rem', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                <li>5 Fingers: Reset state</li>
                <li>1 Finger: Select option</li>
                <li>Closed Fist: Pause tracking</li>
              </ul>
            </div>
          </>
        )}
      </aside>
    </div>
  );
}

export default App;
