import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ThemeProvider } from '../context/ThemeContext';
import { ToastProvider } from '../context/ToastContext';
import { PlatformProvider } from '../context/PlatformContext';
import Toolkit from '../pages/Toolkit';
import Planner from '../pages/Planner';
import CalendarDrafts from '../pages/CalendarDrafts';
import * as api from '../api/apiClient';

vi.mock('../api/apiClient', () => ({
  getDrafts: vi.fn(),
  createDraft: vi.fn(),
  updateDraft: vi.fn(),
  deleteDraft: vi.fn(),
  runToolkitTool: vi.fn(),
}));

const wrap = (ui) =>
  render(
    <MemoryRouter>
      <ThemeProvider>
        <ToastProvider>
          <PlatformProvider>{ui}</PlatformProvider>
        </ToastProvider>
      </ThemeProvider>
    </MemoryRouter>
  );

beforeEach(() => vi.clearAllMocks());

describe('Creator Toolkit', () => {
  it('renders all four tool tabs', () => {
    wrap(<Toolkit />);
    expect(screen.getByText('Repurpose Engine')).toBeInTheDocument();
    expect(screen.getByText('Viral Hooks')).toBeInTheDocument();
    expect(screen.getByText('Captions')).toBeInTheDocument();
    expect(screen.getByText('SEO & Titles')).toBeInTheDocument();
  });

  it('shows results from mocked API', async () => {
    api.runToolkitTool.mockResolvedValue({
      result: { hooks: ['Hook one', 'Hook two'] },
      is_mock: false,
      provider: 'groq',
    });
    wrap(<Toolkit />);
    fireEvent.click(screen.getByText('Viral Hooks'));
    const input = screen.getByPlaceholderText(/morning habits/i);
    fireEvent.change(input, { target: { value: 'AI tools' } });
    fireEvent.click(screen.getByRole('button', { name: /generate/i }));
    await waitFor(() => expect(api.runToolkitTool).toHaveBeenCalled());
    await waitFor(() => expect(screen.getByText('Hook one')).toBeInTheDocument());
  });
});

describe('AI Content Planner', () => {
  it('generates and lists plan items from mocked API', async () => {
    api.runToolkitTool.mockResolvedValue({
      result: {
        items: [
          { date: '2026-12-01', platform: 'instagram', content_type: 'Reel',
            title: 'Launch teaser', idea: 'Tease the product', hook: 'Wait for it',
            caption: 'Caption text', hashtags: ['#launch', '#new'] },
        ],
      },
      is_mock: false,
      provider: 'groq',
    });
    wrap(<Planner />);
    fireEvent.change(screen.getByPlaceholderText(/AI tools for creators/i), { target: { value: 'fitness coaching' } });
    fireEvent.click(screen.getByRole('button', { name: /generate plan/i }));
    await waitFor(() => expect(api.runToolkitTool).toHaveBeenCalledWith('planner', expect.any(Object)));
    await waitFor(() => expect(screen.getByDisplayValue('Launch teaser')).toBeInTheDocument());
    expect(screen.getByText('Add all to Calendar')).toBeInTheDocument();
  });
});

describe('Calendar & Drafts', () => {
  it('renders drafts on their scheduled dates in calendar view', async () => {
    api.getDrafts.mockResolvedValue({
      drafts: [
        {
          draft_id: 'd1', title: 'Scheduled Post', platform: 'youtube',
          status: 'scheduled', scheduled_date: new Date().toISOString().slice(0, 10),
          tags: [], language: 'English',
        },
      ],
      metadata: {},
      total: 1,
    });
    wrap(<CalendarDrafts />);
    await waitFor(() => expect(api.getDrafts).toHaveBeenCalled());
    fireEvent.click(screen.getByTitle('Calendar view'));
    await waitFor(() =>
      expect(screen.getAllByText('Scheduled Post').length).toBeGreaterThan(0)
    );
  });
});
