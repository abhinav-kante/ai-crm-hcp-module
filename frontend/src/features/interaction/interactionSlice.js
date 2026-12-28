import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import apiClient, { errorMessage } from '../../api/client';


// Async thunks
export const fetchInteractions = createAsyncThunk(
  'interaction/fetchAll',
  async (_, { rejectWithValue }) => {
    try {
      const response = await apiClient.get(`/interactions`);
      return response.data;
    } catch (error) {
      return rejectWithValue(errorMessage(error, 'Failed to fetch interactions'));
    }
  }
);

export const createInteraction = createAsyncThunk(
  'interaction/create',
  async (data, { rejectWithValue }) => {
    try {
      const response = await apiClient.post(`/interactions`, data);
      return response.data;
    } catch (error) {
      return rejectWithValue(errorMessage(error, 'Failed to create interaction'));
    }
  }
);

export const updateInteraction = createAsyncThunk(
  'interaction/update',
  async ({ id, data }, { rejectWithValue }) => {
    try {
      const response = await apiClient.put(`/interactions/${id}`, data);
      return response.data;
    } catch (error) {
      return rejectWithValue(errorMessage(error, 'Failed to update interaction'));
    }
  }
);

export const deleteInteraction = createAsyncThunk(
  'interaction/delete',
  async (id, { rejectWithValue }) => {
    try {
      await apiClient.delete(`/interactions/${id}`);
      return id;
    } catch (error) {
      return rejectWithValue(errorMessage(error, 'Failed to delete interaction'));
    }
  }
);

/**
 * Ask the backend for follow-up suggestions about this interaction.
 * Pass { interaction_id } for a saved record, or the draft fields for one
 * still being filled in.
 */
export const fetchSuggestions = createAsyncThunk(
  'interaction/fetchSuggestions',
  async (payload, { rejectWithValue }) => {
    try {
      const response = await apiClient.post('/interactions/suggestions', payload);
      return response.data;
    } catch (error) {
      return rejectWithValue(errorMessage(error, 'Could not generate suggestions'));
    }
  }
);

export const fetchHCPs = createAsyncThunk(
  'interaction/fetchHCPs',
  async (search = '', { rejectWithValue }) => {
    try {
      const response = await apiClient.get(`/hcps`, { params: { search } });
      return response.data;
    } catch (error) {
      return rejectWithValue(errorMessage(error, 'Failed to fetch HCPs'));
    }
  }
);

/**
 * Today's date in the user's own timezone, as YYYY-MM-DD.
 * `toISOString()` would give the UTC date, which is still "yesterday" in
 * India until 05:30 local time.
 */
export const localDate = () => {
  const now = new Date();
  const pad = (n) => String(n).padStart(2, '0');
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
};

/** The current local time as HH:MM. */
export const localTime = () => {
  const now = new Date();
  const pad = (n) => String(n).padStart(2, '0');
  return `${pad(now.getHours())}:${pad(now.getMinutes())}`;
};

/**
 * A blank form. Built by a function, not a constant, so the date and time are
 * read at the moment the form is opened or reset rather than when the page
 * was first loaded.
 */
const blankForm = () => ({
  hcp_id: '',
  hcp_name: '',
  interaction_type: 'Meeting',
  date: localDate(),
  time: localTime(),
  attendees: '',
  topics_discussed: '',
  materials_shared: '',
  samples_distributed: '',
  sentiment: 'Neutral',
  outcomes: '',
  follow_up_actions: '',
});

const interactionSlice = createSlice({
  name: 'interaction',
  initialState: {
    formData: blankForm(),
    interactions: [],
    hcps: [],
    loading: false,
    hcpLoading: false,
    error: null,
    successMessage: null,
    selectedInteraction: null,
    suggestions: [],
    suggestionsLoading: false,
    suggestionsSource: null,
  },
  reducers: {
    setFormField: (state, action) => {
      const { field, value } = action.payload;
      state.formData[field] = value;
    },
    /**
     * Typing a doctor's name by hand invalidates whatever was selected from
     * the dropdown. Without this, editing the text after picking a doctor
     * would keep the old hcp_id and save the interaction against the wrong
     * person.
     */
    setHcpName: (state, action) => {
      state.formData.hcp_name = action.payload;
      state.formData.hcp_id = '';
    },
    selectHcp: (state, action) => {
      state.formData.hcp_id = action.payload.id;
      state.formData.hcp_name = action.payload.name;
    },
    /** Clear the form and leave edit mode, so the next save creates a record. */
    resetForm: (state) => {
      state.formData = blankForm();
      state.selectedInteraction = null;
      state.successMessage = null;
      state.error = null;
      state.suggestions = [];
      state.suggestionsSource = null;
    },
    setSelectedInteraction: (state, action) => {
      state.selectedInteraction = action.payload;
      // Suggestions belong to one interaction; drop the previous set.
      state.suggestions = [];
      state.suggestionsSource = null;
      if (action.payload) {
        state.formData = {
          hcp_id: action.payload.hcp_id,
          hcp_name: action.payload.hcp?.name || '',
          interaction_type: action.payload.interaction_type,
          date: action.payload.date,
          time: action.payload.time || '',
          attendees: action.payload.attendees || '',
          topics_discussed: action.payload.topics_discussed || '',
          materials_shared: action.payload.materials_shared || '',
          samples_distributed: action.payload.samples_distributed || '',
          sentiment: action.payload.sentiment || 'Neutral',
          outcomes: action.payload.outcomes || '',
          follow_up_actions: action.payload.follow_up_actions || '',
        };
      }
    },
    clearMessages: (state) => {
      state.error = null;
      state.successMessage = null;
    },
    /** Show a validation message raised in the UI rather than by the server. */
    setErrorMessage: (state, action) => {
      state.error = action.payload;
      state.successMessage = null;
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch interactions
      .addCase(fetchInteractions.pending, (state) => { state.loading = true; })
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.loading = false;
        state.interactions = action.payload;
      })
      .addCase(fetchInteractions.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      // Create interaction
      .addCase(createInteraction.pending, (state) => { state.loading = true; state.error = null; })
      .addCase(createInteraction.fulfilled, (state, action) => {
        state.loading = false;
        state.interactions.unshift(action.payload);
        state.successMessage = 'Interaction logged successfully!';
        state.formData = blankForm();
        state.selectedInteraction = null;
      })
      .addCase(createInteraction.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      // Update interaction
      .addCase(updateInteraction.pending, (state) => { state.loading = true; })
      .addCase(updateInteraction.fulfilled, (state, action) => {
        state.loading = false;
        const idx = state.interactions.findIndex(i => i.id === action.payload.id);
        if (idx !== -1) state.interactions[idx] = action.payload;
        state.successMessage = 'Interaction updated successfully!';
        // Leave edit mode and clear the form, otherwise pressing save again
        // would create a duplicate of the record just updated.
        state.selectedInteraction = null;
        state.formData = blankForm();
      })
      .addCase(updateInteraction.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      // Delete interaction
      .addCase(deleteInteraction.pending, (state) => { state.loading = true; state.error = null; })
      .addCase(deleteInteraction.fulfilled, (state, action) => {
        state.loading = false;
        state.interactions = state.interactions.filter((i) => i.id !== action.payload);
        state.successMessage = 'Interaction deleted.';
        // If the deleted record was open for editing, leave edit mode.
        if (state.selectedInteraction?.id === action.payload) {
          state.selectedInteraction = null;
          state.formData = blankForm();
        }
      })
      .addCase(deleteInteraction.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      // Follow-up suggestions
      .addCase(fetchSuggestions.pending, (state) => {
        state.suggestionsLoading = true;
      })
      .addCase(fetchSuggestions.fulfilled, (state, action) => {
        state.suggestionsLoading = false;
        state.suggestions = action.payload.suggestions || [];
        state.suggestionsSource = action.payload.source || null;
      })
      .addCase(fetchSuggestions.rejected, (state, action) => {
        state.suggestionsLoading = false;
        state.suggestions = [];
        state.error = action.payload;
      })
      // Fetch HCPs
      .addCase(fetchHCPs.pending, (state) => { state.hcpLoading = true; })
      .addCase(fetchHCPs.fulfilled, (state, action) => {
        state.hcpLoading = false;
        state.hcps = action.payload;
      })
      .addCase(fetchHCPs.rejected, (state, action) => {
        state.hcpLoading = false;
      });
  },
});

export const {
  setFormField,
  setHcpName,
  selectHcp,
  resetForm,
  setSelectedInteraction,
  clearMessages,
  setErrorMessage,
} = interactionSlice.actions;
export default interactionSlice.reducer;
