import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from './App';
import { create } from './api';
import { defaultPlan } from './types';
import type { Look } from './types';

const look: Look = { background: 'cafe', lighting: 'day',
  emma: { outfit: 'shirt', color: '#e97761', hair: 'bun', headphones: false, glasses: false, earrings: true },
  lucas: { outfit: 'knit', color: '#267c78', hair: 'short', headphones: false, glasses: true, watch: false }
};
const plan = { ...defaultPlan, topic: 'Au marché', id: 'test-plan', revision: 1, created: '2026-12-20T10:00:00Z' };
function json(value: unknown, status = 200) { return new Response(JSON.stringify(value), { status, headers: { 'Content-Type': 'application/json' } }); }
const calls: { path: string; body: Record<string, unknown> }[] = [];

beforeEach(() => {
  calls.length = 0;
  sessionStorage.clear();
  HTMLDialogElement.prototype.showModal = function () { this.setAttribute('open', ''); };
  HTMLDialogElement.prototype.close = function () { this.removeAttribute('open'); };
  URL.createObjectURL = vi.fn(() => 'blob:synthetic-preview');
  URL.revokeObjectURL = vi.fn();
  vi.stubGlobal('fetch', vi.fn(async (path: string, options?: RequestInit) => {
    if (options?.body) {
      const body = JSON.parse(String(options.body));
      calls.push({ path, body });
      if (path === '/preview') return new Response(new Blob(['fixture']), { headers: { 'Content-Type': 'image/jpeg' } });
      return json(body);
    }
    if (path === '/planner') return json({ plans: [plan], schedules: [], scheduler_enabled: true, last_tick: '2026-12-20T10:00:00Z', error: null });
    if (path === '/looks') return json({ presets: { 'Coffee break': look }, automatic: 'Coffee break' });
    if (path === '/jobs') return json([{ id: 'ep-0123456789ab', topic: 'La boulangerie', level: 'A1', minutes: 2, provider: 'gemini', stage: 'ready', active: false, created: '2026-12-20T10:00:00Z', look_name: 'Coffee break' }]);
    throw new Error(`Unexpected fixture path ${path}`);
  }));
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe('Planner flows with offline API fixtures', () => {
  it('distinguishes finished production from YouTube publication and exposes downloads', async () => {
    render(<App />);
    await screen.findByText('La boulangerie');
    expect(screen.getByText('YouTube: not published')).toBeTruthy();
    expect(screen.getByRole('link', { name: 'MP4' }).getAttribute('href')).toBe('/media/ep-0123456789ab?download=true');
    await userEvent.click(screen.getByRole('button', { name: 'Watch' }));
    expect(screen.getByRole('dialog').querySelector('video')?.getAttribute('src')).toBe('/media/ep-0123456789ab');
  });

  it('saves a draft without submitting or dispatching production', async () => {
    render(<App />);
    await screen.findByText('La boulangerie');
    await userEvent.click(screen.getByRole('button', { name: 'New topic' }));
    await userEvent.type(screen.getByLabelText('What will they talk about?'), 'Trouver son chemin');
    await userEvent.click(screen.getByRole('button', { name: 'Save plan' }));
    await screen.findByText('Saved. The backend will take care of the timing.');
    const request = calls.find(c => c.path === '/planner/plans')!;
    expect(request.body.plans).toEqual([expect.objectContaining({ topic: 'Trouver son chemin', state: 'draft', timezone: 'Africa/Casablanca' })]);
    expect(calls.some(c => ['/jobs', '/dispatch'].includes(c.path))).toBe(false);
    expect(typeof request.body.request_id).toBe('string');
  });

  it('bulk-adds topics with shared settings and ordered positions', async () => {
    render(<App />);
    await screen.findByText('La boulangerie');
    await userEvent.click(screen.getByRole('button', { name: /Topic plans/ }));
    await userEvent.click(screen.getByRole('button', { name: 'Bulk add' }));
    await userEvent.type(screen.getByLabelText('Topics · one per line'), 'Au café\nÀ la gare');
    await userEvent.click(screen.getByRole('button', { name: 'Save topics' }));
    await waitFor(() => expect(calls.some(c => c.path === '/planner/plans')).toBe(true));
    expect(calls.find(c => c.path === '/planner/plans')!.body.plans).toEqual([
      expect.objectContaining({ topic: 'Au café', position: 100 }), expect.objectContaining({ topic: 'À la gare', position: 101 })
    ]);
  });

  it('saves custom wardrobe, creation date and intended publishing date', async () => {
    render(<App />);
    await screen.findByText('La boulangerie');
    await userEvent.click(screen.getByRole('button', { name: 'New topic' }));
    await userEvent.type(screen.getByLabelText('What will they talk about?'), 'Un dîner en famille');
    await userEvent.click(screen.getByRole('tab', { name: /Visual style/ }));
    await userEvent.selectOptions(screen.getByLabelText('Styling'), 'custom');
    await userEvent.selectOptions(screen.getByLabelText('Environment'), 'library');
    await userEvent.click(screen.getByRole('tab', { name: /Timing/ }));
    await userEvent.selectOptions(screen.getByLabelText('Plan status'), 'active');
    await userEvent.type(screen.getByLabelText('Create video on'), '2027-01-04T09:00');
    await userEvent.type(screen.getByLabelText('Intended publication'), '2027-01-05T18:00');
    await userEvent.click(screen.getByRole('button', { name: 'Save plan' }));
    await waitFor(() => expect(calls.some(c => c.path === '/planner/plans')).toBe(true));
    expect(calls.find(c => c.path === '/planner/plans')!.body.plans).toEqual([expect.objectContaining({
      state: 'active', creation_local: '2027-01-04T09:00', publishing_local: '2027-01-05T18:00',
      style_mode: 'custom', visuals: expect.objectContaining({ background: 'library' })
    })]);
  });

  it('duplicates as a fresh draft and edits using a revision', async () => {
    render(<App />);
    await screen.findByText('La boulangerie');
    await userEvent.click(screen.getByRole('button', { name: /Topic plans/ }));
    await userEvent.click(screen.getByRole('button', { name: 'Duplicate Au marché' }));
    expect((screen.getByLabelText('What will they talk about?') as HTMLTextAreaElement).value).toBe('Au marché (copy)');
    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    await userEvent.click(screen.getByRole('button', { name: 'Edit Au marché' }));
    await userEvent.click(screen.getByRole('button', { name: 'Save plan' }));
    await waitFor(() => expect(calls.find(c => c.path === '/planner/plans/test-plan')?.body.revision).toBe(1));
  });

  it('creates an enabled weekly schedule with downtime behavior', async () => {
    render(<App />);
    await screen.findByText('La boulangerie');
    await userEvent.click(screen.getByRole('button', { name: 'Creation schedules' }));
    await userEvent.click(screen.getByRole('button', { name: 'New schedule' }));
    const dialog = within(screen.getByRole('dialog'));
    await userEvent.click(dialog.getByLabelText(/Enable automatic creation/));
    await userEvent.selectOptions(dialog.getByLabelText('If the computer was off'), 'skip');
    await userEvent.click(dialog.getByRole('button', { name: 'Save schedule' }));
    await waitFor(() => expect(calls.find(c => c.path === '/planner/schedules')?.body.value).toEqual(expect.objectContaining({
      enabled: true, weekdays: [0, 2, 4], timezone: 'Africa/Casablanca', missed_policy: 'skip'
    })));
  });

  it('keeps an idempotency key when a create response is lost', async () => {
    const fetcher = vi.mocked(fetch);
    fetcher.mockRejectedValueOnce(new Error('Lost response'));
    await expect(create('/planner/plans', { plans: [defaultPlan] })).rejects.toThrow('Lost response');
    const first = JSON.parse(String(fetcher.mock.calls[0][1]?.body));
    fetcher.mockResolvedValueOnce(json([]));
    await create('/planner/plans', { plans: [defaultPlan] });
    expect(JSON.parse(String(fetcher.mock.calls[1][1]?.body)).request_id).toBe(first.request_id);
    expect(sessionStorage.getItem('sfe-pending')).toBeNull();
  });
});
