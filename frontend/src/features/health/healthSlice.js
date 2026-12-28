import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import apiClient, { errorMessage } from '../../api/client';

/**
 * Ask the backend whether it is up and whether the AI agent is usable.
 * The header badge reports this instead of always claiming "AI Agent Active".
 */
export const fetchHealth = createAsyncThunk(
  'health/fetch',
  async (_, { rejectWithValue }) => {
    try {
      const response = await apiClient.get('/health');
      return response.data;
    } catch (error) {
      return rejectWithValue(errorMessage(error, 'Backend unreachable'));
    }
  }
);

const healthSlice = createSlice({
  name: 'health',
  initialState: {
    checked: false,
    online: false,
    agentReady: false,
    model: null,
    database: null,
    error: null,
  },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchHealth.fulfilled, (state, action) => {
        state.checked = true;
        state.online = action.payload?.status === 'healthy';
        state.agentReady = Boolean(
          action.payload?.agent_ready ?? action.payload?.groq_configured
        );
        state.model = action.payload?.model || null;
        state.database = action.payload?.database || null;
        state.error = null;
      })
      .addCase(fetchHealth.rejected, (state, action) => {
        state.checked = true;
        state.online = false;
        state.agentReady = false;
        state.error = action.payload;
      });
  },
});

export default healthSlice.reducer;
