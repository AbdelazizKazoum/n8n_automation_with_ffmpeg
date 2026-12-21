export type Host = {
  outfit: string; color: string; hair: string; headphones: boolean; glasses: boolean;
  earrings?: boolean; watch?: boolean;
};
export type Look = { background: string; lighting: string; emma: Host; lucas: Host };
export type Policy = 'catch_up_once' | 'skip';
export type ReelStyle = {
  format: 'conversation' | 'podcast'; recording_mode: string; target_seconds: number;
  background: string; background_image?: string | null; podcast_set: string;
  show_characters: boolean; show_desk: boolean; show_headphones: boolean; show_microphones: boolean;
  left_character: string; right_character: string; left_name?: string; right_name?: string;
  emma_outfit: string; lucas_outfit: string;
};
export type PlanInput = {
  topic: string; level: string; minutes: number; pace: string; provider: string; format: string;
  state: string; group: string; position: number; timezone: string;
  creation_local: string | null; publishing_local: string | null; missed_policy: Policy;
  style_mode: string; preset: string | null; visuals: Look | null;
  reel?: ReelStyle | null;
};
export type Plan = PlanInput & {
  id: string; revision: number; created: string; episode_id?: string; due?: string; creation_due?: string;
  submission?: { visuals: Look }; handoff_error?: string;
};
export type ScheduleInput = {
  name: string; group: string; timezone: string; weekdays: number[]; at: string;
  enabled: boolean; missed_policy: Policy;
  production?: 'episode' | 'reel';
};
export type Schedule = ScheduleInput & {
  id: string; revision: number; next_due: string; next_local?: string; last_run?: string; last_outcome?: string;
};
export type Job = {
  id: string; topic: string; title?: string; level: string; minutes: number; pace: string;
  provider: string; stage: string; step?: string; active: boolean; error?: string;
  created: string; look_name: string; duration?: number;
};
export type Snapshot = {
  plans: Plan[]; schedules: Schedule[]; scheduler_enabled: boolean;
  last_tick: string | null; error: string | null;
};
export type Looks = { presets: Record<string, Look>; automatic: string };

export const planKeys: (keyof PlanInput)[] = ['topic', 'level', 'minutes', 'pace', 'provider', 'format',
  'state', 'group', 'position', 'timezone', 'creation_local', 'publishing_local', 'missed_policy',
  'style_mode', 'preset', 'visuals', 'reel'];
export function planInput(plan: PlanInput): PlanInput {
  return Object.fromEntries(planKeys.map(k => [k, plan[k]])) as PlanInput;
}
export function scheduleInput(schedule: ScheduleInput): ScheduleInput {
  const { name, group, timezone, weekdays, at, enabled, missed_policy, production } = schedule;
  return { name, group, timezone, weekdays, at, enabled, missed_policy, production };
}
export const defaultPlan: PlanInput = {
  topic: '', level: 'A1', minutes: 2, pace: 'natural', provider: 'gemini', format: 'podcast',
  state: 'draft', group: '', position: 100, timezone: 'Africa/Casablanca', creation_local: null,
  publishing_local: null, missed_policy: 'catch_up_once', style_mode: 'automatic', preset: null, visuals: null
};
export const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
export const stages: Record<string, string> = {
  script: 'Writing dialogue', review: 'Reviewing French', voice: 'Recording voices',
  align: 'Aligning subtitles', render: 'Animating scenes', check: 'Checking video', ready: 'Video finished'
};
