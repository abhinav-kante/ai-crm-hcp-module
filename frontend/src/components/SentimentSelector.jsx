import './SentimentSelector.css';

const sentiments = [
  { value: 'Positive', emoji: '😊', color: 'var(--sentiment-positive)' },
  { value: 'Neutral', emoji: '😐', color: 'var(--sentiment-neutral)' },
  { value: 'Negative', emoji: '😞', color: 'var(--sentiment-negative)' },
];

const SentimentSelector = ({ value, onChange }) => {
  return (
    <div className="sentiment-selector">
      <label className="form__label">Observed/Inferred HCP Sentiment</label>
      <div className="sentiment-options">
        {sentiments.map((s) => (
          <label
            key={s.value}
            className={`sentiment-option ${value === s.value ? 'sentiment-option--active' : ''}`}
            style={value === s.value ? { borderColor: s.color, boxShadow: `0 0 12px ${s.color}33` } : {}}
          >
            <input
              type="radio"
              name="sentiment"
              value={s.value}
              checked={value === s.value}
              onChange={() => onChange(s.value)}
            />
            <span className="sentiment-emoji">{s.emoji}</span>
            <span className="sentiment-label">{s.value}</span>
          </label>
        ))}
      </div>
    </div>
  );
};

export default SentimentSelector;
