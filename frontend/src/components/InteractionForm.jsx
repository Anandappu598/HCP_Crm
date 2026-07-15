import React, { useState, useRef } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { 
  User, Calendar, Clock, BookOpen, AlertCircle, FileText, 
  Sparkles, Trash2, Mic, Plus, Check, Play, Square, Loader
} from 'lucide-react';
import { 
  updateFormFields, setConsent, resetForm, addChatMessage, setProcessing, syncFormFromBackend, setCurrentInteractionId
} from '../store/interactionSlice';

export default function InteractionForm() {
  const dispatch = useDispatch();
  const form = useSelector((state) => state.interaction.interactionForm);
  const currentInteractionId = useSelector((state) => state.interaction.currentInteractionId);

  // Lists input stubs
  const [newAttendee, setNewAttendee] = useState('');
  const [newMaterial, setNewMaterial] = useState('');
  const [newSample, setNewSample] = useState('');

  const handleLiteratureClick = (literature) => {
    const currentActions = form.followUpActions ? form.followUpActions.trim() : "";
    const updatedActions = currentActions 
      ? `${currentActions}\n- Follow up: Send paper - ${literature}` 
      : `- Follow up: Send paper - ${literature}`;
      
    dispatch(updateFormFields({ followUpActions: updatedActions }));
  };

  return (
    <div className="crm-form-card">
      <div className="card-header">
        <h2>Log HCP Interaction</h2>
        <button className="reset-btn" onClick={() => dispatch(resetForm())} title="Reset Form">
          <Trash2 size={16} />
          Clear
        </button>
      </div>

      <div className="form-scroll-container">
        {/* Interaction Details Section */}
        <div className="form-section">
          <h3>Interaction Details</h3>
          
          <div className="form-row two-cols">
            <div className="form-group">
              <label>HCP Name</label>
              <div className="input-with-icon">
                <User size={16} className="input-icon" />
                <input 
                  type="text" 
                  value={form.hcpName} 
                  placeholder="No HCP selected (Populated via chat)" 
                  readOnly 
                />
              </div>
            </div>

            <div className="form-group">
              <label>Interaction Type</label>
              <select value={form.interactionType} disabled>
                <option value="Meeting">Meeting</option>
                <option value="Call">Call</option>
                <option value="Email">Email</option>
                <option value="Webex">Webex</option>
                <option value="Conference">Conference</option>
              </select>
            </div>
          </div>

          <div className="form-row two-cols">
            <div className="form-group">
              <label>Date</label>
              <div className="input-with-icon">
                <Calendar size={16} className="input-icon" />
                <input 
                  type="text" 
                  value={form.date} 
                  placeholder="YYYY-MM-DD" 
                  readOnly 
                />
              </div>
            </div>

            <div className="form-group">
              <label>Time</label>
              <div className="input-with-icon">
                <Clock size={16} className="input-icon" />
                <input 
                  type="text" 
                  value={form.time} 
                  placeholder="HH:MM AM/PM" 
                  readOnly 
                />
              </div>
            </div>
          </div>
        </div>

        {/* Attendees Section */}
        <div className="form-section">
          <label className="section-label">Attendees</label>
          <div className="attendee-list">
            {form.attendees.length === 0 ? (
              <span className="placeholder-text">Enter names or search...</span>
            ) : (
              form.attendees.map((att, idx) => (
                <span key={idx} className="attendee-tag">{att}</span>
              ))
            )}
          </div>
        </div>

        {/* Topics Discussed Section */}
        <div className="form-section">
          <label className="section-label">Topics Discussed</label>
          <textarea 
            value={form.topicsDiscussed} 
            placeholder="Describe the clinical topics discussed..." 
            readOnly 
            rows={3}
          />

        </div>

        {/* Compliance Assessment Section */}
        <div className="form-section">
          <h3>🛡️ Compliance Audit Logs</h3>
          <div className="form-row two-cols">
            <div className="form-group">
              <label>Compliance Status</label>
              <div className={`status-badge-inline ${form.complianceStatus === 'Approved' ? 'approved' : form.complianceStatus === 'Warning' ? 'warning' : 'flagged'}`}>
                {form.complianceStatus || 'Pending'}
              </div>
            </div>
            <div className="form-group">
              <label>Audit Notes</label>
              <input type="text" value={form.complianceNotes} readOnly placeholder="No compliance logs generated." />
            </div>
          </div>
        </div>

        {/* Scheduled Sample Deliveries Section */}
        <div className="form-section">
          <h3>📦 Scheduled Sample Orders</h3>
          <div className="tags-container">
            {(!form.scheduledSamples || form.scheduledSamples.length === 0) ? (
              <span className="placeholder-text">No samples orders requested.</span>
            ) : (
              form.scheduledSamples.map((sam, idx) => (
                <span key={idx} className="sample-tag">
                  {sam.quantity}x {sam.sample} (Date: {sam.delivery_date || sam.deliveryDate})
                </span>
              ))
            )}
          </div>
        </div>

        {/* Inferred Sentiment Section */}
        <div className="form-section">
          <label className="section-label">Observed/Inferred HCP Sentiment</label>
          <div className="sentiment-radio-group">
            <div className={`sentiment-option ${form.sentiment === 'Positive' ? 'active positive' : 'disabled'}`}>
              <span className="emoji">🙂</span>
              <span>Positive</span>
            </div>
            <div className={`sentiment-option ${form.sentiment === 'Neutral' ? 'active neutral' : 'disabled'}`}>
              <span className="emoji">😐</span>
              <span>Neutral</span>
            </div>
            <div className={`sentiment-option ${form.sentiment === 'Negative' ? 'active negative' : 'disabled'}`}>
              <span className="emoji">☹️</span>
              <span>Negative</span>
            </div>
          </div>
        </div>

        {/* Outcomes Section */}
        <div className="form-section">
          <label className="section-label">Outcomes</label>
          <textarea 
            value={form.outcomes} 
            placeholder="Key outcomes or agreements..." 
            readOnly 
            rows={2}
          />
        </div>

        {/* Follow-up Actions Section */}
        <div className="form-section">
          <label className="section-label">Follow-up Actions</label>
          <textarea 
            value={form.followUpActions} 
            placeholder="List action items and followups here..." 
            readOnly 
            rows={2}
          />
        </div>

        {/* AI Recommended Scientific Literature */}
        {form.recommendedLiterature && form.recommendedLiterature.length > 0 && (
          <div className="form-section ai-suggestions-box">
            <div className="suggestions-title">
              <Sparkles size={14} className="sparkle-icon" />
              <span>AI Recommended Scientific Literature (Click to add as task)</span>
            </div>
            <div className="suggestions-list">
              {form.recommendedLiterature.map((lit, idx) => (
                <button 
                  key={idx} 
                  type="button" 
                  className="suggestion-item-btn"
                  onClick={() => handleLiteratureClick(lit)}
                >
                  <Plus size={12} />
                  <span>{lit}</span>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>


    </div>
  );
}
