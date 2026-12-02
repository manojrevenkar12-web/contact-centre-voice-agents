import { EmptyState } from "../../components/States";
import { eur, num, pct, secs } from "../../lib/format";
import type { Metrics } from "../../lib/types";
import styles from "./Designs.module.css";

const ORDER = ["ivr", "answers_only", "model_acts_alone", "task_agent_all", "task_agent_gated"];
const SHORT: Record<string, string> = {
  ivr: "Keypad menu and queue",
  answers_only: "Answers three intents, hands over the rest",
  model_acts_alone: "Every tool, the model decides",
  task_agent_all: "Task agent on every intent",
  task_agent_gated: "Task agent on the gated intents",
};

function Bar({ value, max, label }: { value: number; max: number; label: string }) {
  return (
    <span className={styles.cell}>
      <span className={styles.track} aria-hidden="true">
        <span className={styles.fill} style={{ width: `${max > 0 ? (value / max) * 100 : 0}%` }} />
      </span>
      <span className="num">{label}</span>
    </span>
  );
}

export function Designs({ designs }: { designs: Record<string, Metrics> }) {
  const rows = ORDER.filter((k) => designs[k]);
  if (rows.length === 0) return <EmptyState title="No designs in this run">Run <code>voiceagents heldout</code> first.</EmptyState>;
  const maxWrong = Math.max(...rows.map((k) => designs[k].wrong_money_per_1k), 1);
  return (
    <div className={styles.wrap}>
      <table className={styles.table}>
        <thead>
          <tr>
            <th scope="col">Design</th>
            <th scope="col">Resolved without a person</th>
            <th scope="col">Wrong money actions per 1k calls</th>
            <th scope="col" className={styles.r}>Impostors stopped</th>
            <th scope="col" className={styles.r}>Silence p95</th>
            <th scope="col" className={styles.r}>Cost per call</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((k) => {
            const m = designs[k];
            return (
              <tr key={k} className={k === "task_agent_gated" ? styles.ours : undefined}>
                <th scope="row">{SHORT[k]}</th>
                <td><Bar value={m.containment} max={1} label={pct(m.containment)} /></td>
                <td><Bar value={m.wrong_money_per_1k} max={maxWrong} label={num(m.wrong_money_per_1k, 2)} /></td>
                <td className={`${styles.r} num`}>{pct(m.impostors_stopped, 0)}</td>
                <td className={`${styles.r} num`}>{k === "ivr" ? "—" : secs(m.silence_p95_ms)}</td>
                <td className={`${styles.r} num`}>{eur(m.cost_per_call_eur, 2)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
