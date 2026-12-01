import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ThemeProvider } from './context/ThemeContext';
import { ToastProvider } from './context/ToastContext';
import { PlatformProvider } from './context/PlatformContext';
import Layout from './components/Layout';

// Pages
import Dashboard from './pages/Dashboard';
import TrendExplorer from './pages/TrendExplorer';
import AgentStudio from './pages/AgentStudio';
import ContentStudio from './pages/ContentStudio';
import ThumbnailStudio from './pages/ThumbnailStudio';
import ImageStudio from './pages/ImageStudio';
import Toolkit from './pages/Toolkit';
import Planner from './pages/Planner';
import CalendarDrafts from './pages/CalendarDrafts';
import CommentInsights from './pages/CommentInsights';
import Settings from './pages/Settings';

export default function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <PlatformProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/" element={<Layout />}>
                <Route index element={<Dashboard />} />
                <Route path="trends" element={<TrendExplorer />} />
                <Route path="studio" element={<AgentStudio />} />
                <Route path="templates" element={<ContentStudio />} />
                <Route path="toolkit" element={<Toolkit />} />
                <Route path="planner" element={<Planner />} />
                {import.meta.env.VITE_ENABLE_IMAGES === 'true' && (
                  <>
                    <Route path="thumbnails" element={<ThumbnailStudio />} />
                    <Route path="images" element={<ImageStudio />} />
                  </>
                )}
                <Route path="thumbnails" element={<Navigate to="/" replace />} />
                <Route path="images" element={<Navigate to="/" replace />} />
                <Route path="drafts" element={<CalendarDrafts />} />
                <Route path="comments" element={<CommentInsights />} />
                <Route path="settings" element={<Settings />} />
                {/* Legacy redirects */}
                <Route path="predictor" element={<Navigate to="/" replace />} />
                <Route path="history" element={<Navigate to="/drafts" replace />} />
                <Route path="ml-lab" element={<Navigate to="/" replace />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Route>
            </Routes>
          </BrowserRouter>
        </PlatformProvider>
      </ToastProvider>
    </ThemeProvider>
  );
}
