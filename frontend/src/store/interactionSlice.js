import { createSlice } from '@reduxjs/toolkit';

const initialState = {
  interactionForm: {
    hcpName: '',
    interactionType: 'Meeting',
    date: '',
    time: '',
    attendees: [],
    topicsDiscussed: '',
    complianceStatus: 'Pending', // Pending, Approved, Flagged, Warning
    complianceNotes: '',
    scheduledSamples: [],        // list of dicts: {sample, quantity, delivery_date}
    recommendedLiterature: [],    // list of article titles
    sentiment: '', // Positive, Neutral, Negative
    outcomes: '',
    followUpActions: ''
  },
  chat: {
    messages: [
      {
        role: 'assistant',
        content: 'Log interaction details here (e.g., "Met Dr. Smith, discussed Prodo-X efficacy, positive sentiment, shared brochure") or ask for help.',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      }
    ],
    isProcessing: false,
    consentGiven: false
  },
  currentInteractionId: null
};

export const interactionSlice = createSlice({
  name: 'interaction',
  initialState,
  reducers: {
    updateFormFields: (state, action) => {
      state.interactionForm = {
        ...state.interactionForm,
        ...action.payload
      };
    },
    syncFormFromBackend: (state, action) => {
      const data = action.payload;
      if (!data) return;
      
      state.interactionForm.hcpName = data.hcpName || state.interactionForm.hcpName;
      state.interactionForm.interactionType = data.interactionType || state.interactionForm.interactionType;
      state.interactionForm.date = data.date || state.interactionForm.date;
      state.interactionForm.time = data.time || state.interactionForm.time;
      state.interactionForm.attendees = data.attendees || state.interactionForm.attendees;
      state.interactionForm.topicsDiscussed = data.topicsDiscussed || state.interactionForm.topicsDiscussed;
      state.interactionForm.complianceStatus = data.complianceStatus || state.interactionForm.complianceStatus;
      state.interactionForm.complianceNotes = data.complianceNotes || state.interactionForm.complianceNotes;
      state.interactionForm.scheduledSamples = data.scheduledSamples || state.interactionForm.scheduledSamples;
      state.interactionForm.recommendedLiterature = data.recommendedLiterature || state.interactionForm.recommendedLiterature;
      state.interactionForm.sentiment = data.sentiment || state.interactionForm.sentiment;
      state.interactionForm.outcomes = data.outcomes || state.interactionForm.outcomes;
      state.interactionForm.followUpActions = data.followUpActions || state.interactionForm.followUpActions;
    },
    addChatMessage: (state, action) => {
      state.chat.messages.push({
        role: action.payload.role,
        content: action.payload.content,
        timestamp: action.payload.timestamp || new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      });
    },
    setProcessing: (state, action) => {
      state.chat.isProcessing = action.payload;
    },
    setConsent: (state, action) => {
      state.chat.consentGiven = action.payload;
    },
    setCurrentInteractionId: (state, action) => {
      state.currentInteractionId = action.payload;
    },
    resetForm: (state) => {
      state.interactionForm = {
        ...initialState.interactionForm,
        attendees: [],
        scheduledSamples: [],
        recommendedLiterature: []
      };
      state.currentInteractionId = null;
    }
  }
});

export const {
  updateFormFields,
  syncFormFromBackend,
  addChatMessage,
  setProcessing,
  setConsent,
  setCurrentInteractionId,
  resetForm
} = interactionSlice.actions;

export default interactionSlice.reducer;
