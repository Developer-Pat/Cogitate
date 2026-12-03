/**
 * A clean range is a result, not an absence.
 *
 * The component's success branch used to be unreachable: the early return
 * fired whenever the report had no issues, so "no issues detected" could never
 * render.
 */

import { render, screen } from '@/test/test-utils';
import { describe, it, expect } from 'vitest';
import IssueAlerts from '../IssueAlerts';
import type { IssueReport } from '@/services/domain/HistoryService';

const report = (over: Partial<IssueReport> = {}): IssueReport =>
  ({ frequentErrors: [], spikes: [], ...over }) as IssueReport;

describe('IssueAlerts', () => {
  it('renders the success alert for a clean report', () => {
    render(<IssueAlerts issueReport={report()} />);
    expect(screen.getByText('No issues detected in the selected time range')).toBeTruthy();
  });

  it('renders nothing when there is no report at all', () => {
    const { container } = render(<IssueAlerts issueReport={null} />);
    expect(container.textContent).toBe('');
  });

  it('renders the warning for a report with issues', () => {
    render(<IssueAlerts issueReport={report({ frequentErrors: [{ message: 'boom', count: 3 }] as IssueReport['frequentErrors'] })} />);
    expect(screen.getByText('1 frequent error(s) detected')).toBeTruthy();
  });
});
