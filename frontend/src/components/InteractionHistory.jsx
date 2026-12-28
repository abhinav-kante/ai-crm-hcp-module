import { useDispatch, useSelector } from 'react-redux';
import {
  setSelectedInteraction,
  deleteInteraction,
} from '../features/interaction/interactionSlice';
import './InteractionHistory.css';

const InteractionHistory = () => {
  const dispatch = useDispatch();
  const { interactions, loading } = useSelector((state) => state.interaction);

  /** Delete a record, after an explicit confirmation naming what goes. */
  const handleDelete = (event, interaction) => {
    // The whole card opens the record for editing; keep that from firing.
    event.stopPropagation();

    const who = interaction.hcp?.name || `HCP #${interaction.hcp_id}`;
    const confirmed = window.confirm(
      `Delete interaction #${interaction.id} with ${who} on ${interaction.date}?\n\n` +
        'This cannot be undone.'
    );
    if (confirmed) dispatch(deleteInteraction(interaction.id));
  };

  const getSentimentColor = (sentiment) => {
    switch (sentiment) {
      case 'Positive': return 'var(--sentiment-positive)';
      case 'Negative': return 'var(--sentiment-negative)';
      default: return 'var(--sentiment-neutral)';
    }
  };

  const getSentimentEmoji = (sentiment) => {
    switch (sentiment) {
      case 'Positive': return '😊';
      case 'Negative': return '😞';
      default: return '😐';
    }
  };

  const getTypeIcon = (type) => {
    switch (type) {
      case 'Meeting': return '🤝';
      case 'Phone Call': return '📞';
      case 'Email': return '📧';
      case 'Video Call': return '📹';
      case 'Conference': return '🎤';
      default: return '📋';
    }
  };

  if (interactions.length === 0 && !loading) {
    return null;
  }

  return (
    <div className="history">
      <div className="history__header">
        <h2 className="history__title">Recent Interactions</h2>
        <span className="history__count">{interactions.length} logged</span>
      </div>

      {loading && (
        <div className="history__loading">
          <div className="history__skeleton"></div>
          <div className="history__skeleton"></div>
        </div>
      )}

      <div className="history__grid">
        {interactions.map((interaction, idx) => (
          <div
            key={interaction.id}
            className="history-card"
            style={{ animationDelay: `${idx * 0.05}s` }}
            onClick={() => dispatch(setSelectedInteraction(interaction))}
          >
            <div className="history-card__top">
              <div className="history-card__type">
                <span className="type-icon">{getTypeIcon(interaction.interaction_type)}</span>
                <span className="type-label">{interaction.interaction_type}</span>
              </div>
              <div
                className="history-card__sentiment"
                style={{ color: getSentimentColor(interaction.sentiment) }}
              >
                {getSentimentEmoji(interaction.sentiment)} {interaction.sentiment}
              </div>
            </div>

            <div className="history-card__hcp">
              <span className="hcp-name">{interaction.hcp?.name || `HCP #${interaction.hcp_id}`}</span>
              {interaction.hcp?.specialty && (
                <span className="hcp-specialty">{interaction.hcp.specialty}</span>
              )}
            </div>

            <div className="history-card__meta">
              <span className="meta-item">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none">
                  <rect x="3" y="4" width="18" height="18" rx="2" stroke="currentColor" strokeWidth="2"/>
                  <path d="M16 2V6M8 2V6M3 10H21" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
                </svg>
                {interaction.date}
              </span>
              {interaction.time && (
                <span className="meta-item">
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none">
                    <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="2"/>
                    <path d="M12 6V12L16 14" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
                  </svg>
                  {interaction.time}
                </span>
              )}
            </div>

            {interaction.topics_discussed && (
              <p className="history-card__topics">
                {interaction.topics_discussed.length > 120
                  ? interaction.topics_discussed.substring(0, 120) + '...'
                  : interaction.topics_discussed}
              </p>
            )}

            <div className="history-card__footer">
              <span className="card-id">#{interaction.id}</span>
              <div className="card-actions">
                <button
                  type="button"
                  className="card-edit-btn"
                  onClick={() => dispatch(setSelectedInteraction(interaction))}
                >
                  Edit
                </button>
                <button
                  type="button"
                  className="card-delete-btn"
                  onClick={(event) => handleDelete(event, interaction)}
                  aria-label={`Delete interaction #${interaction.id}`}
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default InteractionHistory;
