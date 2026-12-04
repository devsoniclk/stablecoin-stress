# stablecoin-stress

**Run a bank-style stress test on any stablecoin's reserves.**

A stablecoin can hold enough assets in total and still fail a run, because the money is in the wrong place at the wrong hour. `stablecoin-stress` simulates redemptions hour by hour against a reserve portfolio: cash pays first, other assets are sold and settle later, and early sales take a fire-sale haircut that grows with market stress.

```bash
pip install git+https://github.com/devsoniclk/stablecoin-stress
stablecoin-stress examples/reserves.example.json examples/scenarios.json
```

```
supply 1,000,000,000  backing 101.0%  same-day coverage 8.0%  24h coverage 88.0%
SCENARIO                             DEMAND             RESULT  FIRE-SALE LOSS  BACKING AFTER
steady 5% over a week                  5.0%           survived               0         101.1%
confidence shock 25% in 48h           25.0%    short at hour 8      13,500,000          99.6%
```

Scenarios are JSON: a total share of supply over N hours (even or front-loaded), or explicit hourly fractions, plus a haircut multiplier. The treasury policy is simple and stated: it projects the current hour's redemption rate forward and sells the fastest-settling assets first.

**Illustrative example data.** The sample portfolio is not any real issuer. Feed it attested reserve reports to test a real coin. This is a liquidity model, not investment advice. MIT licensed, no dependencies.
