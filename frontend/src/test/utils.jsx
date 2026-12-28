import { configureStore } from '@reduxjs/toolkit';
import { render } from '@testing-library/react';
import { Provider } from 'react-redux';

import interactionReducer from '../features/interaction/interactionSlice';
import chatReducer from '../features/chat/chatSlice';
import healthReducer from '../features/health/healthSlice';

/** A store with the real reducers, optionally pre-loaded with state. */
export const makeStore = (preloadedState) =>
  configureStore({
    reducer: {
      interaction: interactionReducer,
      chat: chatReducer,
      health: healthReducer,
    },
    preloadedState,
  });

/** Render a component inside a fresh Redux store. */
export const renderWithStore = (ui, { preloadedState, store = makeStore(preloadedState) } = {}) => {
  const wrapper = ({ children }) => <Provider store={store}>{children}</Provider>;
  return { store, ...render(ui, { wrapper }) };
};

export const hcpFixture = {
  id: 1,
  name: 'Dr. Priya Sharma',
  specialty: 'Cardiology',
  institution: 'Apollo Hospitals, Mumbai',
};

export const otherHcpFixture = {
  id: 2,
  name: 'Dr. Rajesh Mehta',
  specialty: 'Oncology',
  institution: 'Tata Memorial Hospital',
};

export const interactionFixture = {
  id: 10,
  hcp_id: 1,
  hcp: hcpFixture,
  interaction_type: 'Meeting',
  date: '2026-01-15',
  time: '10:30',
  attendees: '',
  topics_discussed: 'CardioMax efficacy',
  materials_shared: '',
  samples_distributed: '',
  sentiment: 'Positive',
  outcomes: 'Agreed to trial',
  follow_up_actions: '',
};
