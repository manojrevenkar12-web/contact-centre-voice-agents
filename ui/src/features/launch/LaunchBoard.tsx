import { EmptyState } from "../../components/States";
import { StatusChip } from "../../components/StatusChip";
import { eur, num, pct } from "../../lib/format";
import type { LaunchRow } from "../../lib/types";
import styles from "./LaunchBoard.module.css";

export function LaunchBoard({ rows }: { rows: LaunchRow[] }) {
  if (rows.length === 0) return <EmptyState title="No launch plan in this run">Run <code>voiceagents dev</code> to decide one on the dev seeds.</EmptyState>;
  const valued = rows.filter((r) => !["live", "always_a_person"].includes(r.status));
  const max = Math.max(...valued.map((r) => r.value_per_month_eur), 1);
  return (
    <div className={styles.wrap}>
      <table className={styles.table}>
        <caption className={styles.caption}>Decided on dev seeds; the last column replays the held-out calls with the same gate.</caption>
        <thead>
          <tr>
            <th scope="col">Intent</th>
            <th scope="col">Decision</th>
            <th scope="col" className={styles.valueHead}>Value a month</th>
            <th scope="col" className={styles.r}>Resolved</th>
            <th scope="col" className={styles.r}>Wrong money per 1k</th>
            <th scope="col">Held-out check</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const hasValue = !["live", "always_a_person"].includes(r.status);
            return (
              <tr key={r.intent}>
                <th scope="row">
                  {r.label}
                  <span className={styles.sub}>{num(r.volume_per_month)} calls a month (assumed)</span>
                </th>
                <td>
                  <StatusChip status={r.status} />
                  <span className={styles.sub}>{r.why}</span>
                </td>
                <td>
                  {hasValue ? (
                    <span className={styles.value}>
                      <span className={styles.bar} style={{ width: `${Math.max(r.value_per_month_eur, 0) / max * 100}%` }} aria-hidden="true" />
                      <span className="num">{eur(r.value_per_month_eur)}</span>
                    </span>
                  ) : (
                    <span className={styles.sub}>not compared</span>
                  )}
                </td>
                <td className={`${styles.r} num`}>{r.kind === "handover" ? "—" : pct(r.heldout.containment, 0)}</td>
                <td className={`${styles.r} num`}>{r.kind === "handover" ? "—" : num(r.heldout.wrong_money_per_1k, 2)}</td>
                <td>{hasValue ? <StatusChip status={r.heldout_status} /> : <span className={styles.sub}>—</span>}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
