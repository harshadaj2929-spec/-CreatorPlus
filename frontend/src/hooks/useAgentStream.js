/**
 * useAgentStream.js
 * ------------------
 * React hook for streaming the multi-agent pipeline via fetch-based SSE.
 * Uses ReadableStream + TextDecoder (NOT EventSource, which can't send
 * POST bodies or custom headers).
 */

import { useState, useCallback, useRef } from 'react';
import { getHealth, getErrorMessage } from '../api/apiClient';

const API_URL = import.meta.env.VITE_API_URL || '';

/** Get or create a persistent anonymous user ID. */
function getUserId() {
  let id = localStorage.getItem('creatorpulse_user_id');
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem('creatorpulse_user_id', id);
  }
  return id;
}

/**
 * @returns {{
 *   startRun: (params: object) => Promise<void>,
 *   cancelRun: () => void,
 *   agentStates: Record<string, object>,
 *   currentAgent: string | null,
 *   isRunning: boolean,
 *   runComplete: object | null,
 *   runError: string | null,
 * }}
 */
export function useAgentStream() {
  const [agentStates, setAgentStates] = useState({});
  const [currentAgent, setCurrentAgent] = useState(null);
  const [isRunning, setIsRunning] = useState(false);
  const [runComplete, setRunComplete] = useState(null);
  const [runError, setRunError] = useState(null);
  const abortRef = useRef(null);

  const startRun = useCallback(async (params) => {
    // Reset
    setAgentStates({});
    setCurrentAgent(null);
    setIsRunning(true);
    setRunComplete(null);
    setRunError(null);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      // Wake the free-tier backend before opening the SSE stream.
      await getHealth();

      const response = await fetch(`${API_URL}/api/agents/run`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-User-ID': getUserId(),
        },
        body: JSON.stringify(params),
        signal: controller.signal,
      });

      if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        throw new Error(getErrorMessage(err.detail) || `Server error ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          const jsonStr = line.slice(6).trim();
          if (!jsonStr || jsonStr === '[DONE]') continue;

          try {
            const event = JSON.parse(jsonStr);

            switch (event.event) {
              case 'agent_start':
                setCurrentAgent(event.agent);
                setAgentStates((prev) => ({
                  ...prev,
                  [event.agent]: {
                    status: 'running',
                    data: null,
                    startedAt: event.timestamp,
                  },
                }));
                break;

              case 'agent_done':
                setAgentStates((prev) => ({
                  ...prev,
                  [event.agent]: {
                    status: 'done',
                    data: event.data,
                    tokens: event.tokens,
                    provider: event.provider,
                    completedAt: event.timestamp,
                  },
                }));
                break;

              case 'agent_error':
                setAgentStates((prev) => ({
                  ...prev,
                  [event.agent]: {
                    status: 'error',
                    error: event.error,
                    completedAt: event.timestamp,
                  },
                }));
                break;

              case 'revision_start':
                setAgentStates((prev) => ({
                  ...prev,
                  writer: {
                    ...(prev.writer || {}),
                    status: 'revising',
                    revision: event.revision,
                  },
                }));
                break;

              case 'revision_done':
                // Writer data updates come in a subsequent agent_done
                break;

              case 'run_complete':
                setRunComplete(event);
                setIsRunning(false);
                setCurrentAgent(null);
                break;

              case 'run_error':
                setRunError(getErrorMessage(event.error) || 'Pipeline failed');
                setIsRunning(false);
                setCurrentAgent(null);
                break;

              case 'heartbeat':
                // Keep-alive — ignore
                break;

              default:
                break;
            }
          } catch (parseErr) {
            console.warn('SSE parse error:', parseErr, jsonStr);
          }
        }
      }
    } catch (err) {
      if (err.name !== 'AbortError') {
        setRunError(getErrorMessage(err) || 'Pipeline failed');
      }
    } finally {
      setIsRunning(false);
      abortRef.current = null;
    }
  }, []);

  const cancelRun = useCallback(() => {
    if (abortRef.current) {
      abortRef.current.abort();
      setIsRunning(false);
      setCurrentAgent(null);
    }
  }, []);

  return {
    startRun,
    cancelRun,
    agentStates,
    currentAgent,
    isRunning,
    runComplete,
    runError,
  };
}
