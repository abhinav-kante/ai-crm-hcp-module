/**
 * Reducer tests for the data-safety fixes: an HCP id that must not go stale,
 * and edit mode that must not survive a reset, an update or a delete.
 */

import { describe, expect, it, vi, beforeEach, afterEach } from 'vitest';

import reducer, {
  createInteraction,
  deleteInteraction,
  localDate,
  localTime,
  resetForm,
  selectHcp,
  setErrorMessage,
  setHcpName,
  setSelectedInteraction,
  updateInteraction,
} from './interactionSlice';
import { interactionFixture } from '../../test/utils';

const initial = () => reducer(undefined, { type: '@@INIT' });

describe('HCP selection', () => {
  it('stores the id and name when a doctor is picked', () => {
    const state = reducer(initial(), selectHcp({ id: 7, name: 'Dr. Priya Sharma' }));
    expect(state.formData.hcp_id).toBe(7);
    expect(state.formData.hcp_name).toBe('Dr. Priya Sharma');
  });

  it('clears the id as soon as the name is typed over', () => {
    // This is the bug that let a record be saved against the wrong doctor.
    let state = reducer(initial(), selectHcp({ id: 7, name: 'Dr. Priya Sharma' }));
    state = reducer(state, setHcpName('Dr. Rajesh Meh'));
    expect(state.formData.hcp_id).toBe('');
    expect(state.formData.hcp_name).toBe('Dr. Rajesh Meh');
  });
});

describe('edit mode', () => {
  it('fills the form from the interaction being edited', () => {
    const state = reducer(initial(), setSelectedInteraction(interactionFixture));
    expect(state.selectedInteraction.id).toBe(10);
    expect(state.formData.hcp_id).toBe(1);
    expect(state.formData.hcp_name).toBe('Dr. Priya Sharma');
    expect(state.formData.topics_discussed).toBe('CardioMax efficacy');
  });

  it('reset leaves edit mode as well as clearing the form', () => {
    let state = reducer(initial(), setSelectedInteraction(interactionFixture));
    state = reducer(state, resetForm());
    expect(state.selectedInteraction).toBeNull();
    expect(state.formData.hcp_id).toBe('');
    expect(state.formData.topics_discussed).toBe('');
  });

  it('clears the form after an update, so saving again cannot duplicate', () => {
    let state = reducer(initial(), setSelectedInteraction(interactionFixture));
    state = reducer(state, {
      type: updateInteraction.fulfilled.type,
      payload: { ...interactionFixture, sentiment: 'Negative' },
    });
    expect(state.selectedInteraction).toBeNull();
    expect(state.formData.topics_discussed).toBe('');
    expect(state.successMessage).toMatch(/updated/i);
  });

  it('clears the form after a create', () => {
    let state = reducer(initial(), selectHcp({ id: 1, name: 'Dr. Priya Sharma' }));
    state = reducer(state, {
      type: createInteraction.fulfilled.type,
      payload: interactionFixture,
    });
    expect(state.interactions[0].id).toBe(10);
    expect(state.formData.hcp_id).toBe('');
    expect(state.successMessage).toMatch(/logged/i);
  });
});

describe('delete', () => {
  it('removes the record from the list', () => {
    let state = { ...initial(), interactions: [interactionFixture] };
    state = reducer(state, { type: deleteInteraction.fulfilled.type, payload: 10 });
    expect(state.interactions).toHaveLength(0);
    expect(state.successMessage).toMatch(/deleted/i);
  });

  it('leaves edit mode if the deleted record was open', () => {
    let state = reducer(initial(), setSelectedInteraction(interactionFixture));
    state = { ...state, interactions: [interactionFixture] };
    state = reducer(state, { type: deleteInteraction.fulfilled.type, payload: 10 });
    expect(state.selectedInteraction).toBeNull();
    expect(state.formData.hcp_id).toBe('');
  });

  it('keeps edit mode when a different record is deleted', () => {
    let state = reducer(initial(), setSelectedInteraction(interactionFixture));
    state = reducer(state, { type: deleteInteraction.fulfilled.type, payload: 99 });
    expect(state.selectedInteraction.id).toBe(10);
  });
});

describe('messages', () => {
  it('records a UI validation message', () => {
    const state = reducer(initial(), setErrorMessage('Choose a doctor'));
    expect(state.error).toBe('Choose a doctor');
  });
});

describe('local date and time', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it('uses the local date, not the UTC one', () => {
    // 00:30 on 1 July in India is still 19:00 on 30 June in UTC.
    // toISOString() would have given the wrong day.
    vi.setSystemTime(new Date(2026, 6, 1, 0, 30, 0));
    expect(localDate()).toBe('2026-07-01');
    expect(localTime()).toBe('00:30');
  });

  it('a new form picks up the current date, not the page-load date', () => {
    // The old code captured the date in a module-level constant, so a tab
    // left open overnight kept offering yesterday. Each new form rebuilds it.
    vi.setSystemTime(new Date(2026, 0, 2, 9, 0, 0));
    expect(reducer(initial(), resetForm()).formData.date).toBe('2026-01-02');

    vi.setSystemTime(new Date(2026, 0, 3, 9, 0, 0));
    expect(reducer(initial(), resetForm()).formData.date).toBe('2026-01-03');
  });
});
