"""Phone-friendly CSV research runner. Research only; never connects to a broker."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from research_swarm.engine import ResearchSwarm
from research_swarm.guardians import diagnose


def load_candles(path: str):
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = {"open", "high", "low", "close"}
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise ValueError("CSV needs columns: open,high,low,close (timestamp optional)")
        for number, row in enumerate(reader, start=2):
            candle = {key: float(row[key]) for key in required}
            if not all(value > 0 for value in candle.values()):
                raise ValueError(f"Line {number}: prices must be positive")
            if candle["high"] < max(candle["open"], candle["close"], candle["low"]):
                raise ValueError(f"Line {number}: invalid high")
            if candle["low"] > min(candle["open"], candle["close"], candle["high"]):
                raise ValueError(f"Line {number}: invalid low")
            candle["timestamp"] = row.get("timestamp", str(number))
            rows.append(candle)
    if len(rows) < 30:
        raise ValueError("At least 30 candles are required")
    return rows


def run(csv_path: str, state_path: str, output_path: str):
    candles = load_candles(csv_path)
    swarm = ResearchSwarm(count=120)
    state = Path(state_path)
    if state.exists():
        swarm.load_state(state)

    results = []
    # Each decision uses only candles available at that point. Learning happens
    # only after the next candle closes, avoiding look-ahead in the signal.
    for index in range(25, len(candles) - 1):
        window = candles[: index + 1]
        result = swarm.evaluate(
            [c["close"] for c in window],
            [c["high"] for c in window],
            [c["low"] for c in window],
            news_risk="unknown",
        )
        guardian = diagnose(result)
        if not guardian["healthy"]:
            result["decision"] = "WAIT"
            result["reason"] = "Guardian blocked the research result."
        next_return = (candles[index + 1]["close"] / candles[index]["close"]) - 1
        for vote in result["votes"]:
            if vote["signal"]:
                swarm.learn_from_outcome(vote["agent_id"], vote["signal"], next_return)
        results.append({
            "timestamp": candles[index]["timestamp"],
            "close": candles[index]["close"],
            "decision": result["decision"],
            "directional_score": result["directional_score"],
            "next_candle_return": round(next_return, 8),
            "guardian_healthy": guardian["healthy"],
        })

    swarm.save_state(state)
    report = {
        "mode": "research_only",
        "broker_connected": False,
        "orders_sent": 0,
        "candles_read": len(candles),
        "decisions_made": len(results),
        "agents": len(swarm.agents),
        "state_file": str(state),
        "results": results,
    }
    Path(output_path).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Research complete: {len(results)} decisions; 0 broker orders.")
    print(f"Report: {output_path}")
    print(f"Learning state: {state_path}")


def main():
    parser = argparse.ArgumentParser(description="Rapsometeddy phone CSV research runner (paper-only)")
    parser.add_argument("--csv", required=True, help="OHLC CSV file")
    parser.add_argument("--state", default="swarm_state.json")
    parser.add_argument("--output", default="research_report.json")
    args = parser.parse_args()
    run(args.csv, args.state, args.output)


if __name__ == "__main__":
    main()
