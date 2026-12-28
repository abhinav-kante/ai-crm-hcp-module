/**
 * Component tests for the form: creating, editing, resetting and above all
 * selecting the right doctor.
 *
 * The shared Axios client is mocked, so no request leaves the test.
 */

import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), put: vi.fn(), delete: vi.fn() },
  errorMessage: (error, fallback) => error?.response?.data?.detail || fallback,
  API_BASE_URL: '/api',
}));

import apiClient from '../api/client';
import InteractionForm from './InteractionForm';
import {
  hcpFixture,
  interactionFixture,
  otherHcpFixture,
  renderWithStore,
} from '../test/utils';

beforeEach(() => {
  apiClient.get.mockResolvedValue({ data: [hcpFixture, otherHcpFixture] });
  apiClient.post.mockResolvedValue({ data: interactionFixture });
  apiClient.put.mockResolvedValue({ data: interactionFixture });
});

const typeInHcpBox = async (user, text) => {
  const input = screen.getByPlaceholderText('Search or select HCP...');
  await user.clear(input);
  await user.type(input, text);
  return input;
};

describe('choosing a doctor', () => {
  it('saves against the doctor picked from the dropdown', async () => {
    const user = userEvent.setup();
    const { store } = renderWithStore(<InteractionForm />);

    await typeInHcpBox(user, 'Priya');
    await user.click(await screen.findByText('Dr. Priya Sharma'));

    expect(store.getState().interaction.formData.hcp_id).toBe(1);

    await user.type(screen.getByPlaceholderText('Enter key discussion points...'), 'CardioMax');
    await user.click(screen.getByRole('button', { name: 'Log Interaction' }));

    await waitFor(() => expect(apiClient.post).toHaveBeenCalled());
    const [url, payload] = apiClient.post.mock.calls[0];
    expect(url).toBe('/interactions');
    expect(payload.hcp_id).toBe(1);
  });

  it('refuses to save when the name was typed but never selected', async () => {
    const user = userEvent.setup();
    const { store } = renderWithStore(<InteractionForm />);

    // Pick a doctor, then type over the name: the old id must not survive.
    await typeInHcpBox(user, 'Priya');
    await user.click(await screen.findByText('Dr. Priya Sharma'));
    await typeInHcpBox(user, 'Dr. Rajesh Meh');

    expect(store.getState().interaction.formData.hcp_id).toBe('');

    await user.click(screen.getByRole('button', { name: 'Log Interaction' }));

    expect(apiClient.post).not.toHaveBeenCalled();
    expect(store.getState().interaction.error).toMatch(/dropdown/i);
  });

  it('says which field is missing when nothing is entered', async () => {
    const user = userEvent.setup();
    const { store } = renderWithStore(<InteractionForm />);

    await user.click(screen.getByRole('button', { name: 'Log Interaction' }));

    expect(apiClient.post).not.toHaveBeenCalled();
    expect(store.getState().interaction.error).toMatch(/Choose a doctor/i);
  });

  it('shows the doctor currently in the form, not a stale search', async () => {
    const { store } = renderWithStore(<InteractionForm />);
    const user = userEvent.setup();

    await typeInHcpBox(user, 'Priya');
    await user.click(await screen.findByText('Dr. Priya Sharma'));
    expect(screen.getByPlaceholderText('Search or select HCP...')).toHaveValue(
      'Dr. Priya Sharma'
    );

    store.dispatch({ type: 'interaction/resetForm' });
    await waitFor(() =>
      expect(screen.getByPlaceholderText('Search or select HCP...')).toHaveValue('')
    );
  });
});

describe('editing', () => {
  it('updates the open record instead of creating a new one', async () => {
    const user = userEvent.setup();
    const { store } = renderWithStore(<InteractionForm />);

    store.dispatch({
      type: 'interaction/setSelectedInteraction',
      payload: interactionFixture,
    });

    const button = await screen.findByRole('button', { name: 'Update Interaction' });
    await user.click(button);

    await waitFor(() => expect(apiClient.put).toHaveBeenCalled());
    expect(apiClient.put.mock.calls[0][0]).toBe('/interactions/10');
    expect(apiClient.post).not.toHaveBeenCalledWith('/interactions', expect.anything());
  });

  it('returns to create mode after the update succeeds', async () => {
    const user = userEvent.setup();
    const { store } = renderWithStore(<InteractionForm />);

    store.dispatch({
      type: 'interaction/setSelectedInteraction',
      payload: interactionFixture,
    });
    await user.click(await screen.findByRole('button', { name: 'Update Interaction' }));

    expect(await screen.findByRole('button', { name: 'Log Interaction' })).toBeInTheDocument();
    expect(store.getState().interaction.selectedInteraction).toBeNull();
  });
});

describe('reset', () => {
  it('clears the form and leaves edit mode', async () => {
    const user = userEvent.setup();
    const { store } = renderWithStore(<InteractionForm />);

    store.dispatch({
      type: 'interaction/setSelectedInteraction',
      payload: interactionFixture,
    });
    await screen.findByRole('button', { name: 'Update Interaction' });

    await user.click(screen.getByRole('button', { name: 'Reset' }));

    expect(screen.getByRole('button', { name: 'Log Interaction' })).toBeInTheDocument();
    expect(store.getState().interaction.formData.hcp_name).toBe('');
    expect(screen.getByPlaceholderText('Enter key discussion points...')).toHaveValue('');
  });
});

describe('AI follow-up suggestions', () => {
  it('asks the backend about the interaction in the form', async () => {
    const user = userEvent.setup();
    apiClient.post.mockResolvedValue({
      data: { suggestions: ['Send the Phase III data'], source: 'llm' },
    });

    renderWithStore(<InteractionForm />);

    await user.type(
      screen.getByPlaceholderText('Enter key discussion points...'),
      'CardioMax Phase III'
    );
    await user.click(screen.getByRole('button', { name: 'Generate' }));

    expect(await screen.findByText('Send the Phase III data')).toBeInTheDocument();
    expect(apiClient.post).toHaveBeenCalledWith(
      '/interactions/suggestions',
      expect.objectContaining({ topics_discussed: 'CardioMax Phase III' })
    );
  });

  it('shows no hard-coded suggestions before any are generated', () => {
    renderWithStore(<InteractionForm />);
    expect(screen.queryByText(/advisory board invite list/i)).not.toBeInTheDocument();
    expect(screen.getByText(/Enter the topics discussed/i)).toBeInTheDocument();
  });

  it('adds a suggestion to the follow-up field when clicked', async () => {
    const user = userEvent.setup();
    apiClient.post.mockResolvedValue({
      data: { suggestions: ['Book a follow-up call'], source: 'llm' },
    });

    renderWithStore(<InteractionForm />);
    await user.type(screen.getByPlaceholderText('Enter key discussion points...'), 'Topic');
    await user.click(screen.getByRole('button', { name: 'Generate' }));
    await user.click(await screen.findByText('Book a follow-up call'));

    expect(screen.getByPlaceholderText('Enter next steps or tasks...')).toHaveValue(
      '• Book a follow-up call'
    );
  });
});
