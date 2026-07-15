import React, { useState, useEffect, useRef } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { Send, Bot, Loader } from 'lucide-react';
import { 
  addChatMessage, setProcessing, syncFormFromBackend, setCurrentInteractionId 
} from '../store/interactionSlice';

export default function ChatAssistant() {
  const dispatch = useDispatch();
  const messages = useSelector((state) => state.interaction.chat.messages);
  const isProcessing = useSelector((state) => state.interaction.chat.isProcessing);
  const consentGiven = useSelector((state) => state.interaction.chat.consentGiven);
  const currentInteractionId = useSelector((state) => state.interaction.currentInteractionId);

  const [input, setInput] = useState('');
  const chatEndRef = useRef(null);

  // Auto scroll to bottom of chat
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isProcessing]);

  const handleSend = async (e) => {
    if (e) e.preventDefault();
    if (!input.trim() || isProcessing) return;

    const userMessage = input.trim();
    setInput('');

    // 1. Add user message locally
    dispatch(addChatMessage({
      role: 'user',
      content: userMessage
    }));
    dispatch(setProcessing(true));

    // Prepare history payload (exclude system message if needed, but standard history is fine)
    // Send only role and content
    const chatHistory = messages.map(m => ({
      role: m.role,
      content: m.content
    }));

    try {
      // 2. Call FastAPI backend
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          message: userMessage,
          chat_history: chatHistory,
          interaction_id: currentInteractionId,
          consent_given: consentGiven
        })
      });

      const data = await res.json();
      dispatch(setProcessing(false));

      if (data.error) {
        dispatch(addChatMessage({
          role: 'assistant',
          content: `❌ Agent routing error: ${data.error}`
        }));
      } else {
        // 3. Add assistant response
        dispatch(addChatMessage({
          role: 'assistant',
          content: data.assistant_message
        }));

        // 4. Sync form fields
        if (data.updated_fields) {
          dispatch(syncFormFromBackend(data.updated_fields));
        }

        // 5. Save current interaction ID for follow-up edits
        if (data.interaction_id) {
          dispatch(setCurrentInteractionId(data.interaction_id));
        }
      }
    } catch (err) {
      dispatch(setProcessing(false));
      dispatch(addChatMessage({
        role: 'assistant',
        content: `❌ Failed to connect to server: ${err.message}`
      }));
    }
  };

  // Allow Command/Ctrl + Enter to send
  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // Helper to detect message bubble styling type
  const getBubbleClass = (msg) => {
    if (msg.role === 'user') return 'user-bubble';
    
    // Check if assistant message contains success markdown or symbols
    if (msg.content.includes('✅') || msg.content.includes('successfully')) {
      return 'assistant-success-bubble';
    }
    
    return 'assistant-info-bubble';
  };

  // Small helper to render basic markdown in chat (bold, items, emojis)
  const renderMessageContent = (text) => {
    return text.split('\n').map((line, index) => {
      // Handle list bullets
      let cleanLine = line;
      let isBullet = false;
      if (line.startsWith('- ')) {
        cleanLine = line.substring(2);
        isBullet = true;
      }
      
      // Bold text **word**
      const parts = cleanLine.split(/\*\*([^*]+)\*\*/g);
      const content = parts.map((part, i) => {
        if (i % 2 === 1) {
          return <strong key={i}>{part}</strong>;
        }
        return part;
      });

      if (isBullet) {
        return (
          <li key={index} style={{ marginLeft: '12px', listStyleType: 'disc', marginY: '2px' }}>
            {content}
          </li>
        );
      }
      return <p key={index} className="message-line">{content}</p>;
    });
  };

  return (
    <div className="crm-chat-card">
      <div className="chat-header">
        <div className="header-title">
          <Bot className="bot-icon" />
          <div>
            <h3>AI Assistant</h3>
            <span className="subtitle">Log interaction details here via chat</span>
          </div>
        </div>
      </div>

      <div className="chat-messages-container">
        {messages.map((msg, idx) => (
          <div key={idx} className={`chat-message-row ${msg.role}`}>
            <div className={getBubbleClass(msg)}>
              {renderMessageContent(msg.content)}
              <span className="msg-timestamp">{msg.timestamp}</span>
            </div>
          </div>
        ))}

        {isProcessing && (
          <div className="chat-message-row assistant">
            <div className="assistant-info-bubble loading-bubble">
              <Loader className="spinner" size={16} />
              <span>AI is processing your logs...</span>
            </div>
          </div>
        )}
        <div ref={chatEndRef} />
      </div>

      <form className="chat-input-area" onSubmit={handleSend}>
        <textarea
          placeholder="Describe interaction (e.g. 'Today I met with Dr. Smith and discussed product X efficacy. The sentiment was positive, and I shared the brochures.')"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          rows={3}
        />
        <button 
          type="submit" 
          className="send-btn" 
          disabled={!input.trim() || isProcessing}
          title="Send message to AI Assistant"
        >
          <div className="send-btn-inner">
            <span className="letter-a">A</span>
            <span className="word-log">Log</span>
          </div>
        </button>
      </form>
    </div>
  );
}
