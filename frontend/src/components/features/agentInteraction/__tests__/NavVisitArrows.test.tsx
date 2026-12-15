/**
 * The command box's Back / Next arrows — the tab's ordered visit stack as a history control.
 *
 * The box's header carries two arrows; they move backward and forward through the pages this
 * tab actually visited, in order (the shell's `NavVisitRecorder` feeds `services/navVisitStack`
 * from every location change). The keyboard equivalents are Alt+← / Alt+→ in the box's input.
 *
 * This file mounts the section BESIDE the recorder and a tiny routed page, which is the
 * shell's real shape: the stack then fills itself from the navigations the box performs.
 */

import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { NavSearchSection } from '../NavSearchSection';
import { NavVisitRecorder } from '../NavVisitRecorder';
import { useUIStore } from '@/stores/uiStore';
import { clearVisitStack } from '@/services/navVisitStack';

const LocationProbe = () => {
  const loc = useLocation();
  return <span data-testid="loc">{loc.pathname}{loc.search}</span>;
};

const renderShell = (initial = '/') =>
  render(
    <MemoryRouter initialEntries={[initial]}>
      <LocationProbe />
      <NavSearchSection />
      <NavVisitRecorder />
      <Routes>
        <Route path="/" element={<span>dashboard</span>} />
        <Route path="/logs" element={<span>logs</span>} />
        <Route path="/tools" element={<span>tools</span>} />
        <Route path="/sessions" element={<span>sessions</span>} />
      </Routes>
    </MemoryRouter>
  );

const toggle = () => screen.getByRole('checkbox', { name: 'Search / Nav' });
const input = () => screen.queryByLabelText('Search commands') as HTMLInputElement | null;
const loc = () => screen.getByTestId('loc').textContent;

/** Open the box and leave the caret in its input. */
const openBox = () => {
  fireEvent.click(toggle());
  const box = input()!;
  box.focus();
  return box;
};

/** Run a typed command so the page moves in place (the stack records the arrival). */
const run = async (box: HTMLInputElement, command: string) => {
  fireEvent.change(box, { target: { value: command } });
  fireEvent.keyDown(box, { key: 'Enter' });
  await waitFor(() => expect(screen.getByTestId('loc').textContent).not.toBe(''));
};

const backButton = () => screen.getByRole('button', { name: /^Back/ }) as HTMLButtonElement;
const nextButton = () => screen.getByRole('button', { name: /^Next/ }) as HTMLButtonElement;

describe('NavSearchSection — the Back / Next arrows', () => {
  beforeEach(() => {
    useUIStore.setState({ navSearchOpen: false });
    localStorage.clear();
    sessionStorage.clear();
    clearVisitStack();
    (window as unknown as { open: unknown }).open = vi.fn();
  });

  it('draws both arrows in the panel header, disabled until there is somewhere to go', async () => {
    renderShell();
    const box = openBox();

    // the first page of the tab is the only entry — nowhere back, nowhere next
    expect(backButton().disabled).toBe(true);
    expect(nextButton().disabled).toBe(true);

    await run(box, 'nav logs');
    await waitFor(() => expect(loc()).toBe('/logs'));

    // one arrival later the Back arrow is live and NAMES its destination
    await waitFor(() => expect(backButton().disabled).toBe(false));
    expect(backButton().getAttribute('aria-label')).toBe('Back to Dashboard');
    expect(backButton().closest('[data-tip]')?.getAttribute('data-tip')).toBe('Back to Dashboard');
    expect(nextButton().disabled).toBe(true);
    expect(nextButton().closest('[data-tip]')?.getAttribute('data-tip')).toBe('No later page');
  });

  it('Back moves to the previous page, Next returns — a history control', async () => {
    renderShell();
    const box = openBox();
    await run(box, 'nav logs');
    await waitFor(() => expect(loc()).toBe('/logs'));
    await run(box, 'nav tools');
    await waitFor(() => expect(loc()).toBe('/tools'));

    // Back → /logs, and now Next names the page we left
    fireEvent.click(backButton());
    await waitFor(() => expect(loc()).toBe('/logs'));
    await waitFor(() => expect(nextButton().getAttribute('aria-label')).toBe('Next to Tool Management'));

    // Back again → /, the start: Back disables, Next still reaches /logs
    fireEvent.click(backButton());
    await waitFor(() => expect(loc()).toBe('/'));
    await waitFor(() => expect(backButton().disabled).toBe(true));

    // Next walks forward again: / → /logs → /tools
    fireEvent.click(nextButton());
    await waitFor(() => expect(loc()).toBe('/logs'));
    fireEvent.click(nextButton());
    await waitFor(() => expect(loc()).toBe('/tools'));
    await waitFor(() => expect(nextButton().disabled).toBe(true));
  });

  it('a new visit after stepping back discards the forward branch', async () => {
    renderShell();
    const box = openBox();
    await run(box, 'nav logs');
    await waitFor(() => expect(loc()).toBe('/logs'));
    await run(box, 'nav tools');
    await waitFor(() => expect(loc()).toBe('/tools'));

    fireEvent.click(backButton());
    await waitFor(() => expect(loc()).toBe('/logs'));
    await waitFor(() => expect(nextButton().disabled).toBe(false));

    await run(box, 'nav sessions');
    await waitFor(() => expect(loc()).toBe('/sessions'));

    // the tools entry is gone — Next is disabled, Back names Logs
    await waitFor(() => expect(nextButton().disabled).toBe(true));
    expect(backButton().getAttribute('aria-label')).toBe('Back to Logs');
  });

  it('the keyboard equivalents are Alt+← / Alt+→ in the box input', async () => {
    renderShell();
    const box = openBox();
    await run(box, 'nav logs');
    await waitFor(() => expect(loc()).toBe('/logs'));

    // consumed by the box — the browser's own history chord must not fire here
    expect(fireEvent.keyDown(box, { key: 'ArrowLeft', altKey: true })).toBe(false);
    await waitFor(() => expect(loc()).toBe('/'));
    expect(document.activeElement).toBe(box);

    expect(fireEvent.keyDown(box, { key: 'ArrowRight', altKey: true })).toBe(false);
    await waitFor(() => expect(loc()).toBe('/logs'));

    // at the start of the stack the key is still consumed and moves nothing
    fireEvent.keyDown(box, { key: 'ArrowLeft', altKey: true });
    await waitFor(() => expect(loc()).toBe('/'));
    expect(fireEvent.keyDown(box, { key: 'ArrowLeft', altKey: true })).toBe(false);
    expect(loc()).toBe('/');

    // plain Alt+Down is still the combobox's own key, not a history move
    expect(fireEvent.keyDown(box, { key: 'ArrowDown', altKey: true })).toBe(false);
    expect(loc()).toBe('/');
  });

  it('the arrows are the box\'s, whatever it is showing — no list closes them', async () => {
    renderShell();
    const box = openBox();
    await run(box, 'nav logs');
    await waitFor(() => expect(loc()).toBe('/logs'));
    await run(box, 'nav tools');
    await waitFor(() => expect(loc()).toBe('/tools'));

    // with the caret in the input and the Frequent list up, Back still walks the stack
    fireEvent.keyDown(box, { key: 'ArrowDown' });
    fireEvent.click(backButton());
    await waitFor(() => expect(loc()).toBe('/logs'));
  });
});
