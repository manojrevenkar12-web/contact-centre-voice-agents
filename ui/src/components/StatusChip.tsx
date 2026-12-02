import type { Status } from "../lib/types";
import styles from "./StatusChip.module.css";

const META: Record<Status, { label: string; icon: string }> = {
  launch: { label: "Launch", icon: "▲" },
  pilot: { label: "Pilot", icon: "◆" },
  fix_first: { label: "Fix first", icon: "■" },
  shadow: { label: "Shadow", icon: "○" },
  live: { label: "Live", icon: "●" },
  always_a_person: { label: "Always a person", icon: "◐" },
};

export function StatusChip({ status }: { status: Status }) {
  const m = META[status];
  return (
    <span className={`${styles.chip} ${styles[status]}`}>
      <span aria-hidden="true">{m.icon}</span>
      {m.label}
    </span>
  );
}
