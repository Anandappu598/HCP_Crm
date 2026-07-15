import React from 'react';
import InteractionForm from './components/InteractionForm';
import ChatAssistant from './components/ChatAssistant';
import { ShieldCheck, Database, Cpu } from 'lucide-react';

export default function App() {
  return (
    <div className="app-container">
      {/* Premium Dashboard Header */}
      <header className="app-header">
        <div className="header-left">
          <div className="logo-badge">
            <Cpu size={20} className="glow-icon" />
          </div>
          <div>
            <h1>AuraCRM <span className="badge">HCP Module</span></h1>
            <p className="subtitle">AI-First Healthcare Professional CRM Portal</p>
          </div>
        </div>
        <div className="header-right">
          <div className="status-badge compliance">
            <ShieldCheck size={14} />
            <span>HIPAA Compliant</span>
          </div>
          <div className="status-badge database">
            <Database size={14} />
            <span>MySQL Active</span>
          </div>
        </div>
      </header>

      {/* Two-Panel Layout */}
      <main className="dashboard-grid">
        <div className="dashboard-col left">
          <InteractionForm />
        </div>
        <div className="dashboard-col right">
          <ChatAssistant />
        </div>
      </main>
    </div>
  );
}
