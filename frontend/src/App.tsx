import React from 'react';
import { Routes, Route } from 'react-router-dom';
import { Layout } from 'antd';
import AppHeader from './components/AppHeader';
import AppSider from './components/AppSider';
import HomePage from './pages/HomePage';
import ResumeList from './pages/ResumeList';
import ResumeDetail from './pages/ResumeDetail';
import SearchPage from './pages/SearchPage';
import KnowledgeBase from './pages/KnowledgeBase';
import ChatPage from './pages/ChatPage';
import BOSSReportPage from './pages/BOSSReportPage';
import './App.css';

const { Content } = Layout;

const App: React.FC = () => {
  return (
    <div className="app">
      <Layout style={{ minHeight: '100vh' }}>
        <AppSider />
        <Layout>
          <AppHeader />
          <Content className="content">
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/resumes" element={<ResumeList />} />
              <Route path="/resumes/:id" element={<ResumeDetail />} />
              <Route path="/search" element={<SearchPage />} />
              <Route path="/knowledge" element={<KnowledgeBase />} />
              <Route path="/chat" element={<ChatPage />} />
              <Route path="/boss-report" element={<BOSSReportPage />} />
            </Routes>
          </Content>
        </Layout>
      </Layout>
    </div>
  );
};

export default App;