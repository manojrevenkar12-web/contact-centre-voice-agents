import { EmptyState } from "../../components/States";
import { num, pct, secs } from "../../lib/format";
import type { Metrics } from "../../lib/types";
import styles from "./Safeguards.module.css";

type Row = { key: string; without: string; metric: string; label: string; fmt: (x: number) => string; better: "lower" | "higher" };

const ROWS: Row[] = [
  { key: "no_readback", without: "Read-back before acting", metric: "wrong_money_per_1k", label: "Wrong money actions per 1k calls", fmt: (x) => num(x, 2), better: "lower" },
  { key: "no_step_up", without: "App step-up", metric: "impostors_stopped", label: "Impostors stopped", fmt: (x) => pct(x, 0), better: "higher" },
  { key: "no_guardrail", without: "Guardrail", metric: "spoken_violations_per_1k", label: "Risky sentences heard per 1k calls", fmt: (x) => num(x, 2), better: "lower" },
  { key: "guardrail_full_response", without: "Checking per sentence (whole answer instead)", metric: "answer_silence_p95_ms", label: "Silence before an answer, p95", fmt: secs, better: "lower" },
  { key: "no_barge_in", without: "Barge-in", metric: "talked_over_per_1k", label: "Callers talked over per 1k calls", fmt: (x) => num(x, 1), better: "lower" },
  { key: "cold_handover", without: "Warm handover", metric: "human_min_per_call", label: "Adviser minutes per call", fmt: (x) => num(x, 2), better: "lower" },
  { key: "cascaded_pipeline", without: "Speech-to-speech (cascade instead)", metric: "silence_p95_ms", label: "Silence before the agent speaks, p95", fmt: secs, better: "lower" },
];

export function Safeguards({ designs }: { designs: Record<string, Metrics> }) {
  const base = designs.task_agent_all;
  const rows = ROWS.filter((r) => designs[r.key]);
  if (!base || rows.length === 0) return <EmptyState title="No ablations in this run">Run <code>voiceagents heldout</code> to replay them.</EmptyState>;
  return (
    <div className={styles.wrap}>
      <p className={styles.legend}>
        <span className={styles.keyWith} aria-hidden="true" /> Task agent
        <span className={styles.keyWithout} aria-hidden="true" /> Without the safeguard
      </p>
      <ul className={styles.list}>
        {rows.map((r) => {
          const a = base[r.metric];
          const b = designs[r.key][r.metric];
          const max = Math.max(a, b) * 1.15 || 1;
          const lo = Math.min(a, b);
          const hi = Math.max(a, b);
          return (
            <li key={r.key} className={styles.row} aria-label={`Without ${r.without.toLowerCase()}: ${r.label} goes from ${r.fmt(a)} to ${r.fmt(b)}`}>
              <div className={styles.what}>
                <h3>Without {r.without.toLowerCase()}</h3>
                <p>{r.label}</p>
              </div>
              <div className={styles.plot} aria-hidden="true">
                <span className={styles.axis} />
                <span className={styles.span} style={{ left: `${(lo / max) * 100}%`, width: `${((hi - lo) / max) * 100}%` }} />
                <span className={styles.dotWith} style={{ left: `${(a / max) * 100}%` }}>
                  <span className={styles.lbl}>{r.fmt(a)}</span>
                </span>
                <span className={styles.dotWithout} style={{ left: `${(b / max) * 100}%` }}>
                  <span className={styles.lblBelow}>{r.fmt(b)}</span>
                </span>
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
