import { useState, useRef, useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { sendMessage, addUserMessage, clearChat } from '../features/chat/chatSlice';
import { fetchInteractions } from '../features/interaction/interactionSlice';
import './ChatPanel.css';

const ChatPanel = () => {
  const dispatch = useDispatch();
  const { messages, isTyping, sessionId } = useSelector((state) => state.chat);
  const [input, setInput] = useState('');
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  const handleSend = async () => {
    const trimmed = input.trim();
    if (!trimmed) return;

    dispatch(addUserMessage(trimmed));
    setInput('');

    const result = await dispatch(sendMessage({ message: trimmed, sessionId }));
    
    // If an interaction was created/edited, refresh the interaction list
    if (result.payload?.interaction_data) {
      dispatch(fetchInteractions());
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const formatTime = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const renderToolBadges = (toolCalls) => {
    if (!toolCalls || toolCalls.length === 0) return null;
    return (
      <div className="chat-tools">
        {toolCalls.map((tc, idx) => (
          <span key={idx} className="chat-tool-badge">
            <svg width="10" height="10" viewBox="0 0 24 24" fill="none">
              <path d="M14.7 6.3a1 1 0 000 1.4l1.6 1.6a1 1 0 001.4 0l3.77-3.77a6 6 0 01-7.94 7.94l-6.91 6.91a2.12 2.12 0 01-3-3l6.91-6.91a6 6 0 017.94-7.94l-3.76 3.76z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            {tc.tool.replace(/_/g, ' ')}
          </span>
        ))}
      </div>
    );
  };

  return (
    <div className="chat-panel">
      {/* Chat Header */}
      <div className="chat-panel__header">
        <div className="chat-header__info">
          <div className="chat-header__icon">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
              <path d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
          </div>
          <div>
            <h3 className="chat-header__title">AI Assistant</h3>
            <p className="chat-header__subtitle">Log interaction via chat</p>
          </div>
        </div>
        <button className="chat-header__clear" onClick={() => dispatch(clearChat())} title="Clear chat">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
            <path d="M3 6h18M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2m3 0v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6h14z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
        </button>
      </div>

      {/* Chat Messages */}
      <div className="chat-panel__messages">
        {messages.length === 0 && (
          <div className="chat-empty">
            <div className="chat-empty__icon">
              <svg width="32" height="32" viewBox="0 0 24 24" fill="none">
                <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2v10z" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
            </div>
            <p className="chat-empty__text">Log interaction details here</p>
            <p className="chat-empty__hint">
              e.g., <em>"Met Dr. Smith, discussed Product X efficacy, positive sentiment, shared brochure"</em> or ask for help
            </p>
            <div className="chat-empty__quick-actions">
              <button onClick={() => { setInput('Show me all HCPs in Mumbai'); inputRef.current?.focus(); }} className="quick-action">🔍 Search HCPs</button>
              <button onClick={() => { setInput('What follow-ups should I do for Dr. Sharma?'); inputRef.current?.focus(); }} className="quick-action">📋 Suggest Follow-ups</button>
              <button onClick={() => { setInput('Show insights for Dr. Rajesh Mehta'); inputRef.current?.focus(); }} className="quick-action">📊 HCP Insights</button>
            </div>
          </div>
        )}

        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`chat-message chat-message--${msg.role} ${msg.isError ? 'chat-message--error' : ''}`}
          >
            <div className="chat-message__avatar">
              {msg.role === 'user' ? (
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
                  <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2M12 11a4 4 0 100-8 4 4 0 000 8z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              ) : (
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
                  <path d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              )}
            </div>
            <div className="chat-message__body">
              <div className="chat-message__content">{msg.content}</div>
              {renderToolBadges(msg.toolCalls)}
              <span className="chat-message__time">{formatTime(msg.timestamp)}</span>
            </div>
          </div>
        ))}

        {/* Typing Indicator */}
        {isTyping && (
          <div className="chat-message chat-message--assistant">
            <div className="chat-message__avatar">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
                <path d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
            </div>
            <div className="chat-message__body">
              <div className="typing-indicator">
                <span className="typing-dot"></span>
                <span className="typing-dot"></span>
                <span className="typing-dot"></span>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Chat Input */}
      <div className="chat-panel__input">
        <input
          ref={inputRef}
          type="text"
          id="chat-input"
          placeholder="Describe Interaction..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={isTyping}
        />
        <button
          className="chat-send-btn"
          onClick={handleSend}
          disabled={!input.trim() || isTyping}
          title="Send message"
        >
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
            <path d="M12 19V5M5 12l7-7 7 7" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
          Log
        </button>
      </div>
    </div>
  );
};

export default ChatPanel;
