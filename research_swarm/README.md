# Research Swarm — paper/research only

Includes 120 research agents in 12 families and 12 guardian agents.

Guardians detect invalid modes, vote mismatches and news-veto bypasses.
Recovery is deliberately fail-closed: unsafe results are quarantined for review.
They do not rewrite source code or silently change strategies.

No broker, Exness, MT5, order API, live feed, or automated execution is present.
A green CI run validates software tests, not trading profitability.
