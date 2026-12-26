/** The lifecycle UI (agent-lifecycle Phase D): the delete dialog
 * discloses the BOM, the delete reports the archive.
 */

import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import ProfileDetail from '../ProfileDetail';
import { MemoryRouter } from 'react-router-dom';

describe('The delete dialog (BOM disclosure)', () => {
  const profile = {
    id: '42',
    name: 'Probe Agent',
    description: 'd',
    provider: 'deepseek',
    model: 'deepseek-v4-flash',
    system_prompt: '',
    tools: ['web-search', 'file-read'],
    memory: true,
    workspace_key: 'probe-agent',
    cognitive_profile_name: 'chat-skill',
    cognitive_profile_depth: 'shallow',
  };

  const report = {
    deleted: true,
    agent_id: 42,
    agent_name: 'Probe Agent',
    bom: { tool_links: 2, grants: 0, collections: 1, chat_sessions: 0 },
    archived_path: '/home/user/Projects/cogitate/agents/.archived/probe-agent-20260816_000000',
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('opens the BOM dialog with the footprint disclosed', async () => {
    const onDelete = vi.fn().mockResolvedValue(report);
    render(
      <MemoryRouter><ProfileDetail
        profile={profile as never}
        action="edit"
        onSave={vi.fn()}
        onCancel={vi.fn()}
        onDelete={onDelete}
        isSaving={false}
      /></MemoryRouter>
    );

    // the depth marker — the honest family readout (the hardcoded
    // 'deep' chip is gone; the chip now shows the derived family)
    expect(screen.getByText('shallow')).toBeTruthy();

    fireEvent.click(screen.getByText('Delete Profile'));

    // the dialog discloses what will be removed
    expect(await screen.findByText('Delete Probe Agent?')).toBeTruthy();
    expect(screen.getByText(/2 tool link\(s\)/)).toBeTruthy();
    expect(screen.getByText(/Workspace folder/)).toBeTruthy();
  });

  it('renders the BOM dialog in the house shell — a native dialog at the md token', async () => {
    const onDelete = vi.fn().mockResolvedValue(report);
    render(
      <MemoryRouter><ProfileDetail
        profile={profile as never}
        action="edit"
        onSave={vi.fn()}
        onCancel={vi.fn()}
        onDelete={onDelete}
        isSaving={false}
      /></MemoryRouter>
    );

    fireEvent.click(screen.getByText('Delete Profile'));

    const title = await screen.findByText('Delete Probe Agent?');
    const shell = title.closest('dialog') as HTMLDialogElement;
    expect(shell).not.toBeNull();
    expect(shell.open).toBe(true);
    expect(shell.getAttribute('aria-label')).toBe('Delete Probe Agent');
    const panel = shell.firstElementChild as HTMLDivElement;
    expect(panel.style.width).toBe('min(var(--dialog-width-md), 95vw)');
    expect(panel.className).not.toMatch(/\bmax-w-/);
  });

  it('THE ESCAPE PATH: closing the dialog dismisses it without deleting', async () => {
    const onDelete = vi.fn().mockResolvedValue(report);
    render(
      <MemoryRouter><ProfileDetail
        profile={profile as never}
        action="edit"
        onSave={vi.fn()}
        onCancel={vi.fn()}
        onDelete={onDelete}
        isSaving={false}
      /></MemoryRouter>
    );

    fireEvent.click(screen.getByText('Delete Profile'));
    const title = await screen.findByText('Delete Probe Agent?');
    // Escape on a native dialog closes it itself; jsdom has no native Escape, so the `close` event
    // is what stands in for the key press.
    (title.closest('dialog') as HTMLDialogElement).dispatchEvent(new Event('close'));
    await waitFor(() => expect(screen.queryByText('Delete Probe Agent?')).toBeNull());
    expect(onDelete).not.toHaveBeenCalled();
  });

  it('confirming Archive deletes + shows the result report (what still exists)', async () => {
    const onDelete = vi.fn().mockResolvedValue(report);
    render(
      <MemoryRouter><ProfileDetail
        profile={profile as never}
        action="edit"
        onSave={vi.fn()}
        onCancel={vi.fn()}
        onDelete={onDelete}
        isSaving={false}
      /></MemoryRouter>
    );

    fireEvent.click(screen.getByText('Delete Profile'));
    // the dialog's archive outcome — the page also carries a "Delete Profile" button
    const title = await screen.findByText('Delete Probe Agent?');
    const shell = title.closest('dialog') as HTMLDialogElement;
    const archive = [...shell.querySelectorAll('button')].find(
      b => b.textContent?.trim() === 'Archive'
    );
    fireEvent.click(archive!);

    await waitFor(() => expect(onDelete).toHaveBeenCalledWith('42'));

    // the result report: what was removed and where it still exists
    expect(await screen.findByText('Profile archived')).toBeTruthy();
    expect(screen.getByText(/Removed: 2 tool link\(s\), 1 collection\(s\)/)).toBeTruthy();
    expect(screen.getByText(/Still exists — recoverable from the Archived list/)).toBeTruthy();
  });

  it('the dialog offers BOTH outcomes — Archive and Delete permanently', async () => {
    const onDelete = vi.fn().mockResolvedValue(report);
    render(
      <MemoryRouter><ProfileDetail
        profile={profile as never}
        action="edit"
        onSave={vi.fn()}
        onCancel={vi.fn()}
        onDelete={onDelete}
        isSaving={false}
      /></MemoryRouter>
    );

    fireEvent.click(screen.getByText('Delete Profile'));
    const title = await screen.findByText('Delete Probe Agent?');
    const shell = title.closest('dialog') as HTMLDialogElement;
    const labels = [...shell.querySelectorAll('button')].map(b => b.textContent?.trim());
    expect(labels).toContain('Archive');
    expect(labels).toContain('Delete permanently');
    expect(labels).toContain('Cancel');
  });

  it('Delete permanently scrubs the profile in one confirming press and reports nothing remains', async () => {
    const { profileService } = await import('@/services/domain/ProfileService');
    const hardDelete = vi.spyOn(profileService, 'hardDeleteProfile').mockResolvedValue({
      deleted: true,
      agent_id: 42,
      agent_name: 'Probe Agent',
      bom: { tool_links: 2, grants: 0, collections: 1, chat_sessions: 0 },
      archived_path: null,
    });
    const onDelete = vi.fn().mockResolvedValue(report);
    render(
      <MemoryRouter><ProfileDetail
        profile={profile as never}
        action="edit"
        onSave={vi.fn()}
        onCancel={vi.fn()}
        onDelete={onDelete}
        isSaving={false}
      /></MemoryRouter>
    );

    fireEvent.click(screen.getByText('Delete Profile'));
    const title = await screen.findByText('Delete Probe Agent?');
    const shell = title.closest('dialog') as HTMLDialogElement;
    const permanent = [...shell.querySelectorAll('button')].find(
      b => b.textContent?.trim() === 'Delete permanently'
    );
    fireEvent.click(permanent!);

    await waitFor(() => expect(hardDelete).toHaveBeenCalledWith('42'));
    expect(onDelete).not.toHaveBeenCalled();
    expect(await screen.findByText('Profile deleted permanently')).toBeTruthy();
    expect(screen.getByText(/Nothing remains/)).toBeTruthy();
    hardDelete.mockRestore();
  });
});
