# Research Swarm (paper-only)

This package adds a deterministic population of **120 research agents** to
Rapsometeddy Trader. It is an analysis and education feature, not a trading
system. It does not connect to Exness, MT5, brokers, exchanges, or order APIs.

## Design

- 12 research families with 10 parameter variants each (120 agents).
- Families cover trend, momentum, mean reversion, breakouts, volatility,
  ranges, pullbacks, slope, RSI, MACD-like momentum, channels and regime clues.
- A weighted consensus returns RESEARCH_BULLISH, RESEARCH_BEARISH or WAIT.
- High, critical or unknown news risk forces WAIT.
- Agents update bounded research scores only after a hypothetical outcome is
  recorded. Scores are not proof of predictive skill.
- State can be saved to and restored from a local JSON file.

## Run tests

```bash
python -m pip install -r requirements.txt
pytest
```

## Important limitations

- Signals are simplified research heuristics, not validated strategies.
- There is no live feed, news provider, automatic trade execution, broker
  integration, or continuously running service.
- Historical and paper results are hypothetical and may omit spread, slippage,
  liquidity, gaps and other execution effects.
- Learning uses a bounded score update; it does not autonomously rewrite code,
  optimize on future data, or guarantee improvement.
- Keep the existing paper-trading and dashboard behavior unchanged.
