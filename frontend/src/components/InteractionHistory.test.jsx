/** Tests for the history cards: the doctor's name, editing and deleting. */

import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), put: vi.fn(), delete: vi.fn() },
  errorMessage: (error, fallback) => fallback,
  API_BASE_URL: '/api',
}));

import apiClient from '../api/client';
import InteractionHistory from './InteractionHistory';
import { interactionFixture, renderWithStore } from '../test/utils';

const renderHistory = (interactions = [interactionFixture]) => {
  const result = renderWithStore(<InteractionHistory />);
  result.store.dispatch({
    type: 'interaction/fetchAll/fulfilled',
    payload: interactions,
  });
  return result;
};

beforeEach(() => {
  apiClient.delete.mockResolvedValue({ data: { status: 'success' } });
});

describe('cards', () => {
  it("shows the doctor's name, not HCP #id", async () => {
    renderHistory();
    expect(await screen.findByText('Dr. Priya Sharma')).toBeInTheDocument();
    expect(screen.queryByText('HCP #1')).not.toBeInTheDocument();
  });

  it('falls back to HCP #id only when the doctor is missing', async () => {
    renderHistory([{ ...interactionFixture, hcp: null }]);
    expect(await screen.findByText('HCP #1')).toBeInTheDocument();
  });
});

describe('edit', () => {
  it('opens the record in the form', async () => {
    const user = userEvent.setup();
    const { store } = renderHistory();

    await user.click(await screen.findByRole('button', { name: 'Edit' }));

    expect(store.getState().interaction.selectedInteraction.id).toBe(10);
  });
});

describe('delete', () => {
  it('asks for confirmation and then deletes', async () => {
    const user = userEvent.setup();
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(true);
    const { store } = renderHistory();

    await user.click(await screen.findByRole('button', { name: /Delete interaction #10/ }));

    expect(confirm).toHaveBeenCalledWith(expect.stringContaining('Dr. Priya Sharma'));
    expect(confirm).toHaveBeenCalledWith(expect.stringContaining('cannot be undone'));
    await waitFor(() => expect(apiClient.delete).toHaveBeenCalledWith('/interactions/10'));
    await waitFor(() => expect(store.getState().interaction.interactions).toHaveLength(0));

    confirm.mockRestore();
  });

  it('deletes nothing when the confirmation is dismissed', async () => {
    const user = userEvent.setup();
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
    const { store } = renderHistory();

    await user.click(await screen.findByRole('button', { name: /Delete interaction #10/ }));

    expect(apiClient.delete).not.toHaveBeenCalled();
    expect(store.getState().interaction.interactions).toHaveLength(1);

    confirm.mockRestore();
  });

  it('does not open the record for editing when Delete is clicked', async () => {
    const user = userEvent.setup();
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
    const { store } = renderHistory();

    await user.click(await screen.findByRole('button', { name: /Delete interaction #10/ }));

    expect(store.getState().interaction.selectedInteraction).toBeNull();
    confirm.mockRestore();
  });
});
