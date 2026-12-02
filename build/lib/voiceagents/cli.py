"""voiceagents dev | heldout | report | snapshot | serve | analytics"""

from __future__ import annotations

import argparse
import json
import sys

from voiceagents.core.settings import ROOT

SHOW = ("containment", "wrong_money_per_1k", "data_to_impostor_per_1k", "spoken_violations_per_1k", "silence_p95_ms", "cost_per_call_eur")


def main() -> None:
    ap = argparse.ArgumentParser(prog="voiceagents")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("dev", help="run every design on the dev seeds and decide the launch plan")
    sub.add_parser("heldout", help="run once on the held-out seeds with the dev launch plan")
    sub.add_parser("report", help="write the held-out results into the README")
    sub.add_parser("snapshot", help="write ui/public/snapshot.json for the dashboard")
    s = sub.add_parser("serve", help="run the voice agent API")
    s.add_argument("--port", type=int, default=8080)
    s.add_argument("--host", default="127.0.0.1")
    a = sub.add_parser("analytics", help="per-intent funnel with PySpark over exported call records")
    a.add_argument("--calls", type=int, default=2000)
    args = ap.parse_args()

    if args.cmd in ("dev", "heldout"):
        if args.cmd == "heldout" and (ROOT / "results" / "heldout.lock.json").exists():
            sys.exit("held-out results are locked; tune on dev seeds")
        from voiceagents.lab.experiments import write

        res = write(args.cmd)
        print(json.dumps({n: {k: round(m[k], 4) for k in SHOW} for n, m in res["designs"].items()}, indent=1))
        if args.cmd == "dev":
            for r in res["ranking"]:
                print(f"{r['status']:16s} {r['intent']:22s} €{r['value_per_month_eur']:>10,.0f}/month  {r['why']}")
    elif args.cmd == "report":
        from voiceagents.lab.report import write_readme

        write_readme()
    elif args.cmd == "snapshot":
        from voiceagents.lab.snapshot import write_snapshot

        write_snapshot()
    elif args.cmd == "serve":
        import uvicorn

        from voiceagents.api.app import create_app

        uvicorn.run(create_app(), host=args.host, port=args.port)
    elif args.cmd == "analytics":
        from voiceagents.analytics.spark_funnel import main as funnel

        funnel(args.calls)


if __name__ == "__main__":
    main()
