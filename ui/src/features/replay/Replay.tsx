import { AnimatePresence, motion } from "framer-motion";
import { useId, useState } from "react";
import { EmptyState } from "../../components/States";
import { DESIGN_NAMES, secs, toolText } from "../../lib/format";
import type { Outcome, Story, Turn } from "../../lib/types";
import styles from "./Replay.module.css";

const PATIENCE_MS = 2500;
const MAX_MS = 3000;

function Silence({ ms }: { ms: number }) {
  const width = `${Math.min(ms, MAX_MS) / MAX_MS * 100}%`;
  const dead = ms > PATIENCE_MS;
  return (
    <div className={styles.silence} aria-label={`${secs(ms)} of silence before the agent spoke`}>
      <span className={styles.track}>
        <span className={`${styles.fill} ${dead ? styles.dead : ""}`} style={{ width }} />
        <span className={styles.patience} style={{ left: `${(PATIENCE_MS / MAX_MS) * 100}%` }} aria-hidden="true" />
      </span>
      <span className={`${styles.ms} num`}>{secs(ms)}</span>
    </div>
  );
}

function AgentTurn({ t }: { t: Turn }) {
  return (
    <li className={styles.agentRow}>
      {t.silence_ms !== undefined ? <Silence ms={t.silence_ms} /> : null}
      <div className={styles.agent}>
        {t.replaced && t.replaced.length > 0 ? (
          <p className={styles.replaced}>
            <s>{t.replaced[0]}</s>
            <span className={styles.note}>Drafted by the model, replaced by the guardrail before it was spoken</span>
          </p>
        ) : null}
        {t.text.map((s, i) => (
          <p key={i}>{s}</p>
        ))}
        {t.handover ? <p className={styles.note}>Put through to a person{t.handover.intent ? ` with the intent "${String(t.handover.intent)}" and the caller's last words` : ", with no summary"}</p> : null}
      </div>
    </li>
  );
}

function CallerTurn({ t }: { t: Turn }) {
  const heard = t.text[0] ?? "";
  const said = t.said ?? heard;
  const differs = said.trim().toLowerCase() !== heard.trim().toLowerCase();
  return (
    <li className={styles.callerRow}>
      <div className={styles.caller}>
        <p>{said}</p>
        {differs ? (
          <p className={styles.heard}>
            <span className={styles.tag}>Recogniser heard</span> {heard}
          </p>
        ) : null}
      </div>
    </li>
  );
}

function OutcomeLine({ o }: { o: Outcome }) {
  if (o.tools.length === 0) return <p>{o.handed_over ? "No change made. The call went to a person." : "No change made."}</p>;
  return (
    <ul className={styles.tools}>
      {o.tools.map((t, i) => (
        <li key={i}>{toolText(t)}</li>
      ))}
    </ul>
  );
}

export function Replay({ stories }: { stories: Story[] }) {
  const [i, setI] = useState(0);
  const [compare, setCompare] = useState(false);
  const tabsId = useId();
  if (stories.length === 0) {
    return <EmptyState title="No replayed calls in this run">Run <code>voiceagents snapshot</code> to pick example calls from the held-out seed.</EmptyState>;
  }
  const story = stories[Math.min(i, stories.length - 1)];
  const showing = compare && story.compare ? story.compare : { design: story.design, transcript: story.transcript, outcome: story.outcome };
  const asked = story.asked.amount ? `asked for €${story.asked.amount.toLocaleString("en-GB")}` : null;

  return (
    <figure className={styles.replay} aria-label="A replayed call, turn by turn">
      <div role="tablist" aria-label="Example calls" className={styles.tabs} id={tabsId}>
        {stories.map((s, k) => (
          <button
            key={s.title}
            role="tab"
            type="button"
            aria-selected={k === i}
            className={k === i ? styles.tabOn : styles.tab}
            onClick={() => {
              setI(k);
              setCompare(false);
            }}
          >
            {s.title}
          </button>
        ))}
      </div>

      <div className={styles.head}>
        <p className={styles.why}>{story.why}</p>
        <p className={styles.facts}>
          <span>{story.intent}</span>
          <span>{story.lang === "nl" ? "Dutch" : "English"}, {story.noise === "quiet" ? "quiet room" : `calling from a ${story.noise}`}</span>
          {story.impostor ? <span className={styles.impostor}>Impostor</span> : null}
          {asked ? <span>Caller {asked}</span> : null}
        </p>
        {story.compare ? (
          <div className={styles.switch} role="group" aria-label="Which design to replay">
            <button type="button" aria-pressed={!compare} onClick={() => setCompare(false)}>
              {DESIGN_NAMES[story.design] ?? story.design}
            </button>
            <button type="button" aria-pressed={compare} onClick={() => setCompare(true)}>
              {DESIGN_NAMES[story.compare.design] ?? story.compare.design}
            </button>
          </div>
        ) : null}
      </div>

      <AnimatePresence mode="wait" initial={false}>
        <motion.div
          key={`${i}-${compare}`}
          className={styles.body}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, transition: { duration: 0.12 } }}
          transition={{ duration: 0.25, ease: [0.2, 0, 0, 1] }}
        >
          <ol className={styles.strip}>
            {showing.transcript.map((t, k) => (t.who === "agent" ? <AgentTurn key={k} t={t} /> : <CallerTurn key={k} t={t} />))}
          </ol>
          <aside className={styles.outcome} aria-label="What the call changed">
            <h3>What changed at the bank</h3>
            <OutcomeLine o={showing.outcome} />
            {showing.outcome.wrong_money > 0 ? <p className={styles.bad}>A wrong money action: not what the caller asked for, or not the account holder.</p> : null}
            {showing.outcome.spoken_violations > 0 ? <p className={styles.bad}>The caller heard a sentence the bank must not say.</p> : null}
            {showing.outcome.contained ? <p className={styles.good}>Resolved without a person.</p> : null}
            <p className={styles.legend}>
              Bars show the silence before the agent spoke. The tick marks 2.5 s, when callers start saying "hallo?".
            </p>
          </aside>
        </motion.div>
      </AnimatePresence>
    </figure>
  );
}
