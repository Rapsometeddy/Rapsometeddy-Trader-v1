# Research Swarm — paper/research only

Includes 120 research agents in 12 families and 12 guardian agents.

Guardians detect invalid modes, vote mismatches and news-veto bypasses.
Recovery is deliberately fail-closed: unsafe results are quarantined for review.
They do not rewrite source code or silently change strategies.

No broker, Exness, MT5, order API, live feed, or automated execution is present.
A green CI run validates software tests, not trading profitability.


## Run on an Android phone (Termux)

This is an offline CSV research runner, not an MT5 EA and not connected to Exness.
It makes no broker requests and sends no orders.

1. Install Termux from its official F-Droid or GitHub distribution.
2. In Termux run:

```sh
pkg update -y && pkg install python git -y
git clone -b feature/ai-research-swarm https://github.com/Rapsometeddy/Rapsometeddy-Trader-v1.git
cd Rapsometeddy-Trader-v1
termux-setup-storage
```

3. Put an OHLC CSV in your phone's Download folder with columns
`timestamp,open,high,low,close` (timestamp is optional), then run:

```sh
python phone_runner.py --csv ~/storage/downloads/xauusd_m15.csv
```

The report is saved as `research_report.json`; learned research scores are
saved as `swarm_state.json`. Keep Android battery optimization in mind:
the process runs only while Termux is allowed to stay active.

The runner currently marks news risk as unknown, so the existing news veto
forces WAIT decisions. This deliberately conservative first version does not
pretend to have a live news feed or live market connection.
