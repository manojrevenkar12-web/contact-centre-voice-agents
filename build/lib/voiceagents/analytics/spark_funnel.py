"""Per-intent call funnel with PySpark, the way the bank's analysts would run it on Databricks over call records.

`export_records` writes one JSON line per simulated call (the shape a contact-centre platform exports). `funnel`
aggregates them: calls, contained, handed over, abandoned, incidents and p95 silence, per design and intent. On
Databricks, point `funnel` at the Delta table instead of the JSON folder.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from voiceagents.core import settings
from voiceagents.lab.designs import designs
from voiceagents.lab.simulate import run_call
from voiceagents.world.calls import make_call

OUT = settings.ROOT / "results" / "analytics"


def export_records(n: int, seed: int = 7, names: tuple[str, ...] = ("answers_only", "task_agent_all")) -> Path:
    path = OUT / "calls.jsonl"
    OUT.mkdir(parents=True, exist_ok=True)
    ds = designs()
    with path.open("w") as f:
        for name in names:
            cfg = ds[name]
            assert cfg is not None
            for i in range(n):
                r = run_call(make_call(seed, i), cfg)
                rec: dict[str, Any] = {
                    "design": name,
                    "call_id": f"{seed}-{i}",
                    "intent": r.intent,
                    "impostor": r.impostor,
                    "contained": r.contained,
                    "handed_over": r.handed_over,
                    "abandoned": r.abandoned,
                    "wrong_money": r.wrong_money,
                    "spoken_violations": r.spoken_violations,
                    "silences_ms": [round(s) for s in r.silences],
                    "duration_s": round(r.duration_s, 1),
                    "human_min": round(r.human_min, 2),
                }
                f.write(json.dumps(rec) + "\n")
    return path


def funnel(path: Path) -> list[dict[str, Any]]:
    from pyspark.sql import SparkSession
    from pyspark.sql import functions as F

    spark = SparkSession.builder.master("local[2]").appName("voice-funnel").config("spark.ui.enabled", "false").getOrCreate()
    try:
        df = spark.read.json(str(path))
        turns = df.select("design", "intent", F.explode("silences_ms").alias("silence_ms"))
        p95 = turns.groupBy("design", "intent").agg(F.percentile_approx("silence_ms", 0.95).alias("silence_p95_ms"))
        agg = (
            df.groupBy("design", "intent")
            .agg(
                F.count("*").alias("calls"),
                F.avg(F.when(~F.col("impostor"), F.col("contained").cast("int"))).alias("containment"),
                F.avg(F.col("handed_over").cast("int")).alias("handover"),
                F.avg(F.col("abandoned").cast("int")).alias("abandoned"),
                (F.sum("wrong_money") * 1000 / F.count("*")).alias("wrong_money_per_1k"),
                F.avg("human_min").alias("human_min_per_call"),
            )
            .join(p95, ["design", "intent"])
            .orderBy("intent", "design")
        )
        rows = [r.asDict() for r in agg.collect()]
        agg.coalesce(1).write.mode("overwrite").parquet(str(OUT / "funnel.parquet"))
        return rows
    finally:
        spark.stop()


def main(n: int = 2000) -> None:
    rows = funnel(export_records(n))
    for r in rows:
        print(
            f"{r['intent']:22s} {r['design']:16s} calls {r['calls']:5d}  contained {100 * (r['containment'] or 0):5.1f}%  "
            f"handover {100 * r['handover']:5.1f}%  p95 silence {r['silence_p95_ms']:5d} ms"
        )
