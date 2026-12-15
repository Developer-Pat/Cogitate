/**
 * navVisitStack — the ordered visit stack behind the command box's Back / Next arrows.
 *
 * The rules that matter: visits append in order; arriving at the page already on the cursor is
 * a no-op; stepping moves the cursor and the navigation's arrival does NOT append a duplicate;
 * a new visit after stepping back discards the forward branch (a history control's rule); a
 * browser popstate moves the cursor over an adjacent entry instead of recording a new visit;
 * the store is per-tab (sessionStorage), bounded, and degrades to empty when corrupt.
 */

import { describe, it, expect, beforeEach } from 'vitest';
import {
  clearVisitStack,
  recordHistoryMove,
  recordReplacedVisit,
  recordVisit,
  stepVisitBack,
  stepVisitNext,
  subscribeVisitStack,
  visitStack,
} from '../navVisitStack';

describe('navVisitStack', () => {
  beforeEach(() => {
    clearVisitStack();
    sessionStorage.clear();
    localStorage.clear();
  });

  it('starts empty', () => {
    const s = visitStack();
    expect(s.entries).toEqual([]);
    expect(s.cursor).toBe(-1);
    expect(s.canBack).toBe(false);
    expect(s.canNext).toBe(false);
    expect(s.backTo).toBeNull();
    expect(s.nextTo).toBeNull();
  });

  it('appends visits in order and names what the arrows would do', () => {
    recordVisit('/logs', 'Logs');
    recordVisit('/tools', 'Tool Management');
    const s = visitStack();
    expect(s.entries).toEqual([
      { to: '/logs', label: 'Logs' },
      { to: '/tools', label: 'Tool Management' },
    ]);
    expect(s.cursor).toBe(1);
    expect(s.canBack).toBe(true);
    expect(s.backTo).toEqual({ to: '/logs', label: 'Logs' });
    expect(s.canNext).toBe(false);
    expect(s.nextTo).toBeNull();
  });

  it('arriving at the page already on the cursor is a no-op', () => {
    recordVisit('/logs', 'Logs');
    recordVisit('/logs', 'Logs');
    recordVisit('/logs');
    expect(visitStack().entries.length).toBe(1);
  });

  it('a later label replaces the stored one without adding a row', () => {
    recordVisit('/logs');
    recordVisit('/logs', 'Logs');
    expect(visitStack().entries).toEqual([{ to: '/logs', label: 'Logs' }]);
  });

  it('step moves the cursor, and the arrival that follows does not re-append', () => {
    recordVisit('/a');
    recordVisit('/b');
    recordVisit('/c');

    const back = stepVisitBack();
    expect(back?.to).toBe('/b');
    // the navigation to the stepped entry arrives — the recorder calls recordVisit
    recordVisit('/b');
    const s = visitStack();
    expect(s.entries.map((e) => e.to)).toEqual(['/a', '/b', '/c']);
    expect(s.cursor).toBe(1);
    expect(s.nextTo?.to).toBe('/c');

    const next = stepVisitNext();
    expect(next?.to).toBe('/c');
    recordVisit('/c');
    expect(visitStack().entries.length).toBe(3);
    expect(visitStack().cursor).toBe(2);
  });

  it('steps refuse at the ends', () => {
    recordVisit('/a');
    expect(stepVisitBack()).toBeNull();
    expect(stepVisitNext()).toBeNull();
  });

  it('a new visit after stepping back discards the forward branch', () => {
    recordVisit('/a');
    recordVisit('/b');
    recordVisit('/c');
    stepVisitBack(); // at /b
    recordVisit('/d');
    const s = visitStack();
    expect(s.entries.map((e) => e.to)).toEqual(['/a', '/b', '/d']);
    expect(s.cursor).toBe(2);
    expect(s.canNext).toBe(false);
    expect(s.canBack).toBe(true);
  });

  it('a browser history move walks the cursor over an adjacent entry, not a new visit', () => {
    recordVisit('/a');
    recordVisit('/b');
    recordVisit('/c');

    recordHistoryMove('/b');
    expect(visitStack().entries.map((e) => e.to)).toEqual(['/a', '/b', '/c']);
    expect(visitStack().cursor).toBe(1);

    recordHistoryMove('/c');
    expect(visitStack().entries.length).toBe(3);
    expect(visitStack().cursor).toBe(2);

    // a destination that is not adjacent is honestly a fresh visit
    recordHistoryMove('/elsewhere');
    expect(visitStack().entries.map((e) => e.to)).toEqual(['/a', '/b', '/c', '/elsewhere']);
    expect(visitStack().cursor).toBe(3);
  });

  it('a REPLACE navigation overwrites the page on the cursor and adds no back step', () => {
    recordVisit('/a', 'A');
    recordVisit('/b', 'B');
    recordReplacedVisit('/c', 'C');
    const s = visitStack();
    expect(s.entries.map((e) => e.to)).toEqual(['/a', '/c']);
    expect(s.cursor).toBe(1);
    expect(s.canBack).toBe(true);
    expect(s.backTo?.to).toBe('/a');
  });

  it('keeps queries — two settings tabs are two distinct entries', () => {
    recordVisit('/settings?tab=general', 'Settings -> General');
    recordVisit('/settings?tab=appearance', 'Settings -> Appearance (themes)');
    const s = visitStack();
    expect(s.entries.length).toBe(2);
    expect(s.backTo?.label).toBe('Settings -> General');
  });

  it('is bounded — a history control, not a log', () => {
    for (let i = 0; i < 150; i++) recordVisit('/page-' + i);
    const s = visitStack();
    expect(s.entries.length).toBe(100);
    expect(s.cursor).toBe(99);
    expect(s.entries[0].to).toBe('/page-50');
  });

  it('lives in sessionStorage — the tab owns its own history', () => {
    recordVisit('/logs');
    expect(sessionStorage.getItem('cog-nav-visits')).toContain('/logs');
    expect(localStorage.getItem('cog-nav-visits')).toBeNull();
  });

  it('degrades to empty on a corrupt store rather than throwing, and still records', () => {
    sessionStorage.setItem('cog-nav-visits', '{not json at all');
    expect(() => visitStack()).not.toThrow();
    expect(visitStack().entries).toEqual([]);
    recordVisit('/logs', 'Logs');
    expect(visitStack().entries).toEqual([{ to: '/logs', label: 'Logs' }]);
  });

  it('notifies subscribers on change, and stops after unsubscribe', () => {
    let calls = 0;
    const off = subscribeVisitStack(() => {
      calls += 1;
    });
    recordVisit('/a');
    stepVisitBack(); // no-op at the start — no notify
    recordVisit('/b');
    stepVisitBack();
    stepVisitNext();
    const afterSteps = calls;
    expect(afterSteps).toBeGreaterThanOrEqual(4);
    off();
    recordVisit('/c');
    expect(calls).toBe(afterSteps);
  });
});
