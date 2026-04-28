import { useState, useEffect, useCallback } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  setFormField,
  resetForm,
  createInteraction,
  updateInteraction,
  fetchHCPs,
  clearMessages,
} from '../features/interaction/interactionSlice';
import SentimentSelector from './SentimentSelector';
import './InteractionForm.css';

const INTERACTION_TYPES = ['Meeting', 'Phone Call', 'Email', 'Video Call', 'Conference'];

const InteractionForm = () => {
  const dispatch = useDispatch();
  const { formData, hcps, loading, selectedInteraction, hcpLoading } = useSelector(
    (state) => state.interaction
  );
  const [showHCPDropdown, setShowHCPDropdown] = useState(false);
  const [hcpSearch, setHcpSearch] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [aiSuggestions, setAiSuggestions] = useState([
    'Schedule follow-up meeting in 2 weeks',
    'Send clinical trial Phase III publication',
    'Add Dr. Sharma to advisory board invite list',
  ]);

  // Debounced HCP search
  useEffect(() => {
    const timer = setTimeout(() => {
      if (hcpSearch.length >= 1) {
        dispatch(fetchHCPs(hcpSearch));
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [hcpSearch, dispatch]);

  const handleHCPSelect = (hcp) => {
    dispatch(setFormField({ field: 'hcp_id', value: hcp.id }));
    dispatch(setFormField({ field: 'hcp_name', value: hcp.name }));
    setHcpSearch(hcp.name);
    setShowHCPDropdown(false);
  };

  const handleChange = (field) => (e) => {
    dispatch(setFormField({ field, value: e.target.value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    dispatch(clearMessages());

    if (!formData.hcp_id) {
      return;
    }

    const payload = {
      hcp_id: parseInt(formData.hcp_id),
      interaction_type: formData.interaction_type,
      date: formData.date,
      time: formData.time,
      attendees: formData.attendees,
      topics_discussed: formData.topics_discussed,
      materials_shared: formData.materials_shared,
      samples_distributed: formData.samples_distributed,
      sentiment: formData.sentiment,
      outcomes: formData.outcomes,
      follow_up_actions: formData.follow_up_actions,
    };

    if (selectedInteraction) {
      dispatch(updateInteraction({ id: selectedInteraction.id, data: payload }));
    } else {
      dispatch(createInteraction(payload));
    }
  };

  const handleVoiceNote = () => {
    if (!('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) {
      alert('Speech recognition is not supported in your browser.');
      return;
    }

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = 'en-US';

    if (isListening) {
      recognition.stop();
      setIsListening(false);
      return;
    }

    setIsListening(true);
    recognition.start();

    recognition.onresult = (event) => {
      let transcript = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        transcript += event.results[i][0].transcript;
      }
      dispatch(setFormField({ field: 'topics_discussed', value: formData.topics_discussed + ' ' + transcript }));
    };

    recognition.onerror = () => setIsListening(false);
    recognition.onend = () => setIsListening(false);
  };

  return (
    <div className="interaction-form">
      <div className="form__header">
        <h2 className="form__title">Log HCP Interaction</h2>
        <p className="form__description">Record interaction details with healthcare professionals</p>
      </div>

      <form onSubmit={handleSubmit} className="form__body">
        {/* Section: Interaction Details */}
        <div className="form__section">
          <h3 className="form__section-title">Interaction Details</h3>

          <div className="form__grid form__grid--2col">
            {/* HCP Name */}
            <div className="form__field">
              <label className="form__label">HCP Name</label>
              <div className="hcp-search">
                <input
                  type="text"
                  id="hcp-name-input"
                  placeholder="Search or select HCP..."
                  value={hcpSearch || formData.hcp_name}
                  onChange={(e) => {
                    setHcpSearch(e.target.value);
                    setShowHCPDropdown(true);
                    dispatch(setFormField({ field: 'hcp_name', value: e.target.value }));
                  }}
                  onFocus={() => setShowHCPDropdown(true)}
                  onBlur={() => setTimeout(() => setShowHCPDropdown(false), 200)}
                />
                {showHCPDropdown && hcps.length > 0 && (
                  <div className="hcp-dropdown">
                    {hcps.map((hcp) => (
                      <div
                        key={hcp.id}
                        className="hcp-dropdown__item"
                        onClick={() => handleHCPSelect(hcp)}
                      >
                        <span className="hcp-dropdown__name">{hcp.name}</span>
                        <span className="hcp-dropdown__meta">
                          {hcp.specialty} &middot; {hcp.institution}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Interaction Type */}
            <div className="form__field">
              <label className="form__label">Interaction Type</label>
              <select
                id="interaction-type-select"
                value={formData.interaction_type}
                onChange={handleChange('interaction_type')}
              >
                {INTERACTION_TYPES.map((type) => (
                  <option key={type} value={type}>{type}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="form__grid form__grid--2col">
            {/* Date */}
            <div className="form__field">
              <label className="form__label">Date</label>
              <input
                type="date"
                id="interaction-date"
                value={formData.date}
                onChange={handleChange('date')}
              />
            </div>

            {/* Time */}
            <div className="form__field">
              <label className="form__label">Time</label>
              <input
                type="time"
                id="interaction-time"
                value={formData.time}
                onChange={handleChange('time')}
              />
            </div>
          </div>

          {/* Attendees */}
          <div className="form__field">
            <label className="form__label">Attendees</label>
            <input
              type="text"
              id="attendees-input"
              placeholder="Enter names or search..."
              value={formData.attendees}
              onChange={handleChange('attendees')}
            />
          </div>
        </div>

        {/* Section: Discussion */}
        <div className="form__section">
          <h3 className="form__section-title">Discussion & Content</h3>

          {/* Topics Discussed */}
          <div className="form__field">
            <label className="form__label">Topics Discussed</label>
            <textarea
              id="topics-textarea"
              placeholder="Enter key discussion points..."
              value={formData.topics_discussed}
              onChange={handleChange('topics_discussed')}
              rows={3}
            />
          </div>

          {/* Voice Note Button */}
          <button
            type="button"
            className={`btn-voice ${isListening ? 'btn-voice--active' : ''}`}
            onClick={handleVoiceNote}
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
              <path d="M12 1C11.2044 1 10.4413 1.31607 9.87868 1.87868C9.31607 2.44129 9 3.20435 9 4V12C9 12.7956 9.31607 13.5587 9.87868 14.1213C10.4413 14.6839 11.2044 15 12 15C12.7956 15 13.5587 14.6839 14.1213 14.1213C14.6839 13.5587 15 12.7956 15 12V4C15 3.20435 14.6839 2.44129 14.1213 1.87868C13.5587 1.31607 12.7956 1 12 1Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              <path d="M19 10V12C19 13.8565 18.2625 15.637 16.9497 16.9497C15.637 18.2625 13.8565 19 12 19C10.1435 19 8.36301 18.2625 7.05025 16.9497C5.7375 15.637 5 13.8565 5 12V10" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              <path d="M12 19V23M8 23H16" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            {isListening ? 'Listening... (Click to stop)' : 'Summarize from Voice Note (Requires Consent)'}
          </button>

          {/* Materials Shared */}
          <div className="form__field">
            <label className="form__label">Materials Shared</label>
            <input
              type="text"
              id="materials-input"
              placeholder="e.g., Clinical Brochure, Trial Results PDF..."
              value={formData.materials_shared}
              onChange={handleChange('materials_shared')}
            />
          </div>

          {/* Samples Distributed */}
          <div className="form__field">
            <label className="form__label">Samples Distributed</label>
            <input
              type="text"
              id="samples-input"
              placeholder="e.g., CardioMax 50mg x 10 packs..."
              value={formData.samples_distributed}
              onChange={handleChange('samples_distributed')}
            />
          </div>
        </div>

        {/* Section: Outcomes */}
        <div className="form__section">
          <h3 className="form__section-title">Outcomes & Follow-up</h3>

          {/* Sentiment */}
          <SentimentSelector
            value={formData.sentiment}
            onChange={(val) => dispatch(setFormField({ field: 'sentiment', value: val }))}
          />

          {/* Outcomes */}
          <div className="form__field">
            <label className="form__label">Outcomes</label>
            <textarea
              id="outcomes-textarea"
              placeholder="Key outcomes or agreements..."
              value={formData.outcomes}
              onChange={handleChange('outcomes')}
              rows={2}
            />
          </div>

          {/* Follow-up Actions */}
          <div className="form__field">
            <label className="form__label">Follow-up Actions</label>
            <textarea
              id="followup-textarea"
              placeholder="Enter next steps or tasks..."
              value={formData.follow_up_actions}
              onChange={handleChange('follow_up_actions')}
              rows={2}
            />
          </div>

          {/* AI Suggested Follow-ups */}
          {aiSuggestions.length > 0 && (
            <div className="ai-suggestions">
              <p className="ai-suggestions__label">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none">
                  <path d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
                AI Suggested Follow-ups:
              </p>
              <div className="ai-suggestions__list">
                {aiSuggestions.map((suggestion, idx) => (
                  <button
                    key={idx}
                    type="button"
                    className="ai-suggestion__chip"
                    onClick={() => {
                      const current = formData.follow_up_actions;
                      const newVal = current ? `${current}\n• ${suggestion}` : `• ${suggestion}`;
                      dispatch(setFormField({ field: 'follow_up_actions', value: newVal }));
                    }}
                  >
                    <span className="chip__icon">+</span>
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Submit Buttons */}
        <div className="form__actions">
          <button
            type="button"
            className="btn btn--ghost"
            onClick={() => dispatch(resetForm())}
          >
            Reset
          </button>
          <button
            type="submit"
            className="btn btn--primary"
            disabled={loading || !formData.hcp_id}
          >
            {loading ? (
              <span className="btn__loader"></span>
            ) : selectedInteraction ? (
              'Update Interaction'
            ) : (
              'Log Interaction'
            )}
          </button>
        </div>
      </form>
    </div>
  );
};

export default InteractionForm;
