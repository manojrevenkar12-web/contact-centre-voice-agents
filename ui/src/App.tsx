import { motion } from "framer-motion";
import styles from "./App.module.css";
import { ErrorState, Section, Skeleton } from "./components/States";
import { Designs } from "./features/designs/Designs";
import { LaunchBoard } from "./features/launch/LaunchBoard";
import { Replay } from "./features/replay/Replay";
import { Safeguards } from "./features/safeguards/Safeguards";
import { eur, num, pct } from "./lib/format";
import { useSnapshot } from "./lib/useSnapshot";

export function App() {
  const load = useSnapshot();
  const d = load.state === "ready" ? load.data : null;
  const gated = d?.designs.task_agent_gated;
  const today = d?.designs.answers_only;
  return (
    <div className={styles.page}>
      <header className={styles.masthead}>
        <p className={styles.product}>contact-centre-voice-agents</p>
        <p className={styles.meta}>{d ? `Held-out seeds ${d.seeds.join(", ")}, config ${d.config_hash}` : "Loading the replay"}</p>
      </header>

      <motion.div
        className={styles.hero}
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, ease: [0.2, 0, 0, 1] }}
      >
        <h1>Which call should the voice agent take next?</h1>
        <p className={styles.lede}>
          {gated && today
            ? `${num(gated.calls)} simulated calls per design, in Dutch and English, from quiet rooms, streets and cars. The task agent on the intents that passed the launch gate resolves ${pct(gated.containment, 0)} of genuine calls without a person, against ${pct(today.containment, 0)} for a voice agent that only answers questions, and saves ${eur(today.cost_per_call_eur - gated.cost_per_call_eur, 2)} per call.`
            : "Thousands of simulated calls replayed through each design, scored against what every caller actually meant."}
        </p>
      </motion.div>

      {load.state === "loading" ? (
        <>
          <Skeleton tall />
          <Skeleton lines={5} />
        </>
      ) : load.state === "error" ? (
        <ErrorState message={load.message} onRetry={load.retry} />
      ) : (
        <>
          <Section id="replay" title="Replay a call" lede="Each example is a held-out call. Switch the design to hear the same caller, with the same recognition errors, through a different agent.">
            <Replay stories={load.data.stories} />
          </Section>
          <Section id="launch" title="Launch next, intent by intent" lede="Each intent's calls are replayed through the task agent. It launches when wrong money actions, disclosures to impostors and risky sentences stay under the gate and enough calls get resolved.">
            <LaunchBoard rows={load.data.launch} />
          </Section>
          <Section id="designs" title="Five ways to run the phone line" lede="Same callers, same luck. Letting the model decide resolves as many calls but acts on what it misheard and on whoever is calling.">
            <Designs designs={load.data.designs} />
          </Section>
          <Section id="safeguards" title="What each safeguard buys" lede="Each row removes one safeguard from the task agent and replays the same calls.">
            <Safeguards designs={load.data.designs} />
          </Section>
          <footer className={styles.footer}>
            Simulated callers, recogniser and model; volumes and costs are assumptions in <code>config/</code>. Portfolio project, not affiliated with any bank.
          </footer>
        </>
      )}
    </div>
  );
}
