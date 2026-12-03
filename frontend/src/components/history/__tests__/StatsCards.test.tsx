/**
 * The summary cards must not confuse "no errors" with "no measurement".
 *
 * The bug this pins: `errorCount || calculatedErrorCount` turned an explicit 0
 * into the histogram's count, so the one input that says "there are none" was
 * the one input the component ignored.
 */

import { render, screen } from '@/test/test-utils';
import { describe, it, expect } from 'vitest';
import StatsCards from '../StatsCards';
import type { LogHistogram } from '@/services/domain/HistoryService';

const hist = (count: number): LogHistogram[] => [
  {
    message: 'boom',
    count,
    levels: ['error'],
    firstSeen: new Date('2026-12-03T07:00:00Z'),
    lastSeen: new Date('2026-12-03T07:00:00Z'),
    sources: [],
  },
];

describe('StatsCards', () => {
  it('keeps an explicit zero instead of falling back to the histogram', () => {
    render(<StatsCards histogram={hist(9)} errorCount={0} warningCount={0} totalLogs={0} />);
    expect(screen.getByText('Total Logs').nextElementSibling?.textContent).toBe('0');
    expect(screen.getByText('Errors').nextElementSibling?.textContent).toBe('0');
    expect(screen.getByText('Warnings').nextElementSibling?.textContent).toBe('0');
  });

  it("falls back to the histogram's own counts when the prop is absent", () => {
    render(<StatsCards histogram={hist(9)} />);
    expect(screen.getByText('Errors').nextElementSibling?.textContent).toBe('9');
    expect(screen.getByText('Total Logs').nextElementSibling?.textContent).toBe('N/A');
  });
});
