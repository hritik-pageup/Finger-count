import { useState, useEffect } from 'react';
import axios from 'axios';
import { Hand, Activity } from 'lucide-react';

const API_BASE = "http://127.0.0.1:8000";
const FINGER_NAMES = ["Thumb", "Index", "Middle", "Ring", "Pinky"];

function HandCard({ hand }) {
  return (
    <div className="card hand-card">
      <div className="hand-card-header">
        <div className="hand-card-title">
          <Hand size={18} style={hand.label === "Left" ? { transform: 'scaleX(-1)' } : undefined} />
          Hand #{hand.id}
          <span className="hand-tag">{hand.label}</span>
        </div>
        <div className="hand-card-total">{hand.total}</div>
      </div>
      <div className="finger-row">
        {FINGER_NAMES.map((name, i) => {
          const up = !!hand.fingers?.[i];
          return (
            <div key={name} className={`finger-pill ${up ? 'up' : ''}`} title={up ? "Extended" : "Folded"}>
              {name}
            </div>
          );
        })}
      </div>
    </div>
  );
}

function App() {
  const [status, setStatus] = useState({ hands: [], hand_count: 0, total: 0, max_hands: 10 });

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const res = await axios.get(`${API_BASE}/api/status`);
        setStatus(res.data);
      } catch (err) {
        console.error("Fetch error:", err);
      }
    };
    fetchStatus();
    const interval = setInterval(fetchStatus, 300);
    return () => clearInterval(interval);
  }, []);

  const hands = status.hands || [];
  const leftCount = hands.filter(h => h.label === "Left").length;
  const rightCount = hands.length - leftCount;

  return (
    <div className="app-container">
      <aside className="card">
        <div className="logo" style={{ marginBottom: '2rem' }}>
          <Hand size={32} color="#818cf8" />
          <span>Finger Count</span>
        </div>

        <div className="stat-card" style={{ marginBottom: '1rem', borderColor: status.total > 0 ? 'var(--primary)' : 'var(--border)' }}>
          <div className="total-value">{status.total ?? 0}</div>
          <div className="stat-label">Total Fingers</div>
        </div>

        <div className="stats-grid" style={{ marginBottom: '1.5rem' }}>
          <div className="stat-card">
            <div className="stat-value" style={{ color: hands.length ? 'var(--success)' : 'var(--text-muted)' }}>{hands.length}</div>
            <div className="stat-label">Hands</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{leftCount} / {rightCount}</div>
            <div className="stat-label">Left / Right</div>
          </div>
        </div>

        <div className="item-meta" style={{ display: 'flex', gap: '0.4rem', lineHeight: 1.5 }}>
          <Activity size={14} style={{ flexShrink: 0, marginTop: '0.15rem' }} />
          Detects up to {status.max_hands ?? 10} hands at once. Hands are numbered left to right as they appear on screen.
        </div>
      </aside>

      <main className="video-section">
        <div className="video-container">
          <div className="video-placeholder" style={{ zIndex: 1 }}>
            <div className="placeholder-icon-container">
              <div className="placeholder-glow"></div>
              <Hand className="placeholder-icon" size={64} />
            </div>
            <div className="placeholder-text">
              <div className="placeholder-title">Live Feed</div>
              <div className="placeholder-subtitle">Initialising camera...</div>
            </div>
          </div>

          <img
            src={`${API_BASE}/video_feed`}
            alt="Live Stream"
            className="video-feed"
            style={{ position: 'relative', zIndex: 2 }}
            onError={(e) => { e.target.style.display = 'none'; }}
          />

          <div className="overlay-badge" style={{ zIndex: 3 }}>
            <div className="pulse"></div>
            LIVE · {hands.length} hand{hands.length === 1 ? "" : "s"}
          </div>
        </div>

        <div className="hands-grid">
          {hands.map(hand => <HandCard key={hand.id} hand={hand} />)}
          {hands.length === 0 && (
            <div className="card" style={{ textAlign: 'center', color: 'var(--text-muted)' }}>
              No hands detected. Show your hands to the camera.
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
