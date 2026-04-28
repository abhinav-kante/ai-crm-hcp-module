import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import axios from 'axios';

const API_BASE = 'http://localhost:8000/api';

// Async thunks
export const fetchInteractions = createAsyncThunk(
  'interaction/fetchAll',
  async (_, { rejectWithValue }) => {
    try {
      const response = await axios.get(`${API_BASE}/interactions`);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch interactions');
    }
  }
);

export const createInteraction = createAsyncThunk(
  'interaction/create',
  async (data, { rejectWithValue }) => {
    try {
      const response = await axios.post(`${API_BASE}/interactions`, data);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to create interaction');
    }
  }
);

export const updateInteraction = createAsyncThunk(
  'interaction/update',
  async ({ id, data }, { rejectWithValue }) => {
    try {
      const response = await axios.put(`${API_BASE}/interactions/${id}`, data);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to update interaction');
    }
  }
);

export const fetchHCPs = createAsyncThunk(
  'interaction/fetchHCPs',
  async (search = '', { rejectWithValue }) => {
    try {
      const response = await axios.get(`${API_BASE}/hcps`, { params: { search } });
      return response.data;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch HCPs');
    }
  }
);

const initialFormState = {
  hcp_id: '',
  hcp_name: '',
  interaction_type: 'Meeting',
  date: new Date().toISOString().split('T')[0],
  time: new Date().toTimeString().slice(0, 5),
  attendees: '',
  topics_discussed: '',
  materials_shared: '',
  samples_distributed: '',
  sentiment: 'Neutral',
  outcomes: '',
  follow_up_actions: '',
};

const interactionSlice = createSlice({
  name: 'interaction',
  initialState: {
    formData: { ...initialFormState },
    interactions: [],
    hcps: [],
    loading: false,
    hcpLoading: false,
    error: null,
    successMessage: null,
    selectedInteraction: null,
  },
  reducers: {
    setFormField: (state, action) => {
      const { field, value } = action.payload;
      state.formData[field] = value;
    },
    resetForm: (state) => {
      state.formData = { ...initialFormState };
      state.successMessage = null;
      state.error = null;
    },
    setSelectedInteraction: (state, action) => {
      state.selectedInteraction = action.payload;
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
        state.formData = { ...initialFormState };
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
        state.selectedInteraction = null;
      })
      .addCase(updateInteraction.rejected, (state, action) => {
        state.loading = false;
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

export const { setFormField, resetForm, setSelectedInteraction, clearMessages } = interactionSlice.actions;
export default interactionSlice.reducer;
