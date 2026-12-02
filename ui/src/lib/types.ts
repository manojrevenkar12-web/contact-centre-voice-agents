export type Metrics = {
  calls: number;
  genuine: number;
  impostors: number;
  containment: number;
  handover: number;
  abandoned: number;
  wrong_money_per_1k: number;
  wrong_other_per_1k: number;
  data_to_impostor_per_1k: number;
  impostors_stopped: number;
  spoken_violations_per_1k: number;
  readback_caught_per_1k: number;
  talked_over_per_1k: number;
  silence_p50_ms: number;
  silence_p95_ms: number;
  answer_silence_p95_ms: number;
  human_min_per_call: number;
  cost_per_call_eur: number;
  [k: string]: number;
};

export type Status = "launch" | "pilot" | "fix_first" | "shadow" | "live" | "always_a_person";

export type LaunchRow = {
  intent: string;
  label: string;
  kind: string;
  status: Status;
  why: string;
  volume_per_month: number;
  value_per_month_eur: number;
  heldout_status: Status;
  heldout: Metrics;
};

export type Turn = {
  who: "agent" | "caller";
  text: string[];
  said?: string;
  silence_ms?: number;
  act?: string;
  blocked?: string[];
  replaced?: string[];
  handover?: Record<string, unknown> | null;
};

export type Outcome = {
  contained: boolean;
  handed_over: boolean;
  wrong_money: number;
  spoken_violations: number;
  tools: { tool: string; args: Record<string, string | number> }[];
};

export type Story = {
  title: string;
  why: string;
  design: string;
  lang: "nl" | "en";
  noise: string;
  impostor: boolean;
  intent: string;
  asked: { amount: number | null; region: string | null };
  transcript: Turn[];
  outcome: Outcome;
  compare?: { design: string; transcript: Turn[]; outcome: Outcome };
};

export type Snapshot = {
  seeds: number[];
  config_hash: string;
  labels: Record<string, string>;
  designs: Record<string, Metrics>;
  launch: LaunchRow[];
  stories: Story[];
};
