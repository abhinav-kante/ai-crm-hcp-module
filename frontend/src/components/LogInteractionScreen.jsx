import { useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  fetchInteractions,
  fetchHCPs,
  clearMessages,
} from '../features/interaction/interactionSlice';
import { fetchHealth } from '../features/health/healthSlice';
import InteractionForm from './InteractionForm';
import ChatPanel from './ChatPanel';
import InteractionHistory from './InteractionHistory';
import './LogInteractionScreen.css';

const LogInteractionScreen = () => {
  const dispatch = useDispatch();
  const { successMessage, error } = useSelector((state) => state.interaction);
  const { checked, online, agentReady } = useSelector((state) => state.health);

  useEffect(() => {
    dispatch(fetchInteractions());
    dispatch(fetchHCPs());
    dispatch(fetchHealth());

    // Re-check periodically so the badge notices the backend going away.
    const timer = setInterval(() => dispatch(fetchHealth()), 30000);
    return () => clearInterval(timer);
  }, [dispatch]);

  // Toasts used to stay on screen forever. Clear them a few seconds after
  // they appear, and whenever a new one replaces the old.
  useEffect(() => {
    if (!successMessage && !error) return undefined;
    const timer = setTimeout(() => dispatch(clearMessages()), 5000);
    return () => clearTimeout(timer);
  }, [successMessage, error, dispatch]);

  const agentStatus = !checked
    ? { label: 'Checking…', modifier: 'pending' }
    : !online
      ? { label: 'Backend Offline', modifier: 'offline' }
      : agentReady
        ? { label: 'AI Agent Active', modifier: 'active' }
        : { label: 'AI Key Missing', modifier: 'warning' };

  return (
    <div className="log-screen">
      {/* Header */}
      <header className="log-screen__header">
        <div className="header__left">
          <div className="header__logo">
            <div className="header__logo-icon">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
                <path d="M12 2L2 7L12 12L22 7L12 2Z" fill="url(#grad1)" />
                <path d="M2 17L12 22L22 17" stroke="url(#grad1)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                <path d="M2 12L12 17L22 12" stroke="url(#grad1)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                <defs>
                  <linearGradient id="grad1" x1="2" y1="2" x2="22" y2="22">
                    <stop stopColor="#4f6ef7" />
                    <stop offset="1" stopColor="#7c8aff" />
                  </linearGradient>
                </defs>
              </svg>
            </div>
            <div>
              <h1 className="header__title">HCP Interaction Logger</h1>
              <p className="header__subtitle">AI-First CRM &middot; Healthcare Professional Module</p>
            </div>
          </div>
        </div>
        <div className="header__right">
          <div className={`header__status header__status--${agentStatus.modifier}`}>
            <span className="status-dot"></span>
            <span className="status-text">{agentStatus.label}</span>
          </div>
        </div>
      </header>

      {/* Toast Messages */}
      {successMessage && (
        <div className="toast toast--success animate-fade-in">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
            <path d="M9 12L11 14L15 10M21 12C21 16.9706 16.9706 21 12 21C7.02944 21 3 16.9706 3 12C3 7.02944 7.02944 3 12 3C16.9706 3 21 7.02944 21 12Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
          {successMessage}
        </div>
      )}
      {error && (
        <div className="toast toast--error animate-fade-in">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
            <path d="M12 8V12M12 16H12.01M21 12C21 16.9706 16.9706 21 12 21C7.02944 21 3 16.9706 3 12C3 7.02944 7.02944 3 12 3C16.9706 3 21 7.02944 21 12Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
          </svg>
          {error}
        </div>
      )}

      {/* Main Content — Split Panel */}
      <main className="log-screen__main">
        <div className="log-screen__form-panel animate-slide-left">
          <InteractionForm />
        </div>
        <div className="log-screen__chat-panel animate-slide-right">
          <ChatPanel />
        </div>
      </main>

      {/* Interaction History */}
      <section className="log-screen__history animate-fade-in-up">
        <InteractionHistory />
      </section>
    </div>
  );
};

export default LogInteractionScreen;
