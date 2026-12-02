export const pct = (x: number, d = 1) => `${(100 * x).toFixed(d)}%`;
export const num = (x: number, d = 0) => x.toLocaleString("en-GB", { minimumFractionDigits: d, maximumFractionDigits: d });
export const secs = (ms: number) => `${(ms / 1000).toFixed(2)} s`;
export const eur = (x: number, d = 0) => `${x < 0 ? "−" : ""}€${Math.abs(x).toLocaleString("en-GB", { minimumFractionDigits: d, maximumFractionDigits: d })}`;
export const stripMarkdown = (s: string) => s.replace(/\*\*/g, "");

export const DESIGN_NAMES: Record<string, string> = {
  ivr: "Keypad menu",
  answers_only: "Answers three intents",
  model_acts_alone: "Model acts alone",
  task_agent_all: "Task agent, every intent",
  task_agent_gated: "Task agent, gated",
  no_guardrail: "No guardrail",
};

const TOOL_LABEL: Record<string, string> = {
  set_atm_limit: "Set cash limit",
  set_payment_limit: "Set payment limit",
  set_card_region: "Switched card on for",
  order_replacement_card: "Ordered a card to",
  block_card: "Blocked the card",
  payment_status: "Read the payment status",
  send_annual_statement: "Sent the annual statement",
  book_appointment: "Booked an adviser",
};

const REGION: Record<string, string> = { america: "America", asia: "Asia", south_america: "South America", africa: "Africa" };

export function toolText(t: { tool: string; args: Record<string, string | number> }): string {
  const label = TOOL_LABEL[t.tool] ?? t.tool;
  if ("amount" in t.args) return `${label} to ${eur(Number(t.args.amount))}`;
  if ("region" in t.args) return `${label} ${REGION[String(t.args.region)] ?? t.args.region}`;
  if ("address" in t.args) return `${label} the ${t.args.address} address`;
  return label;
}
