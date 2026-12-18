import React, { useState } from 'react';
import { PlatformProvider } from './context/PlatformContext';
import DashboardLayout from './layouts/DashboardLayout';
import OverviewPage from './pages/OverviewPage';
import MultimodalPage from './pages/MultimodalPage';
import DataSciencePage from './pages/DataSciencePage';
import MachineLearningPage from './pages/MachineLearningPage';
import DecisionSupportPage from './pages/DecisionSupportPage';
import NlpPage from './pages/NlpPage';
import VisionPage from './pages/VisionPage';
import GenAiPage from './pages/GenAiPage';

export default function App() {
  const [activeTab, setActiveTab] = useState('overview');

  const renderPage = () => {
    switch (activeTab) {
      case 'overview':
        return <OverviewPage onNavigate={setActiveTab} />;
      case 'multimodal':
        return <MultimodalPage />;
      case 'data-science':
        return <DataSciencePage />;
      case 'machine-learning':
        return <MachineLearningPage />;
      case 'decision-support':
        return <DecisionSupportPage />;
      case 'nlp':
        return <NlpPage />;
      case 'vision':
        return <VisionPage />;
      case 'genai':
        return <GenAiPage />;
      default:
        return <OverviewPage onNavigate={setActiveTab} />;
    }
  };

  return (
    <PlatformProvider>
      <DashboardLayout activeTab={activeTab} onSelectTab={setActiveTab}>
        {renderPage()}
      </DashboardLayout>
    </PlatformProvider>
  );
}
