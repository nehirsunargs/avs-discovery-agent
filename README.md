# AVS Opportunity Discovery Agent

An autonomous agent that scans the crypto ecosystem weekly to identify protocols that would benefit from EigenLayer shared security but haven't adopted it yet. Outputs a ranked digest of AVS candidates with revenue estimates, timing signals, and risk analysis.

## Background

EigenLayer's growth depends on protocols building on top of it as AVSs (Actively Validated Services). Bridges, oracle networks, RWA attestation layers, and sequencers all need decentralized validation — but bootstrapping a validator set from scratch is slow and expensive. EigenLayer solves this by letting protocols inherit Ethereum's cryptoeconomic security instead.

The BD problem: finding which protocols actually need this, and when.

Built the agent after researching Turkey's crypto ecosystem. Turkey has ~$200B in annual on-chain volume (largest in MENA), driven largely by lira instability and cross-border payment friction. Projects like BiLira (Turkish lira stablecoin) and DigiliraPAY (cross-border payment gateway for Turkish SMEs) need AVS-grade attestation infrastructure for payment settlement but have no path to bootstrapping their own validator set. I seeded the agent with these projects and built it to find similar ones at scale globally.

## What it does

Every run, the agent:

1. Fetches ~140 real protocols from DeFiLlama (bridges, oracles, RWA, restaking, DA layers with TVL $100K–$100M on EVM chains) and targeted GitHub search for EigenLayer ecosystem repos
2. Sends each project to Claude with its description, TVL, chains, and docs — Claude extracts structured signals: validation type, token status, chain alignment, team size, pre-launch status
3. Scores each project across five dimensions using a weighted framework
4. Runs three-part analysis on candidates: timing signals, revenue estimates, risk flags
5. Outputs a ranked digest with grades A through D
6. Caches all Claude calls — future runs only pay API costs for new projects

## Scoring framework

Each project is scored 0–10 across five dimensions:

| Dimension | Weight | Rationale |
|---|---|---|
| Security need | 30% | Does this protocol genuinely require decentralized off-chain validation? |
| Bootstrap difficulty | 25% | How hard would it be to build their own validator set? Small team, no token, early stage all score higher |
| Timing | 20% | Pre-launch is the sweet spot — security architecture not yet committed |
| Ethereum alignment | 15% | EigenLayer is Ethereum-native; EVM projects integrate most cleanly |
| Traction potential | 10% | Proxy for restaked ETH they might attract, based on TVL comparables |

Projects that fundamentally don't need external validators (pure smart contract protocols, protocols with their own large validator sets) are disqualified before scoring rather than penalized — the disqualifier layer runs first.

## Three-part candidate analysis

For every Grade A and B project, the agent runs:

**Why now signals** — real-time indicators the project is actively thinking about security: GitHub commit spikes, recent releases, open issues mentioning validators, hiring signals in docs

**Revenue estimate** — projected annual fee revenue to EigenLayer operators based on TVL and comparable AVS fee rates (5bps for bridges from LayerZero/Axelar comparables, 3bps for oracles from Chainlink node economics). Example: Grvt Bridge at $54M TVL → est. $9,500–$28,500/year to operators, ~$108M in attracted restaked ETH

**Risk flags** — honest downside analysis: existing token (own staking path available), established validator set (switching costs high), prior security incident, competing security system already integrated, very low TVL (limited budget for operator fees)

## Latest results (May 30, 2026)

Scanned 138 protocols. 9 Grade A, 80 Grade B, 12 Grade C, 37 Grade D.

Top candidates:

| Project | Score | Type | TVL | Key signal |
|---|---|---|---|---|
| LVR-Auction-Hook | 7.5/10 | AVS | — | Already built on EigenLayer for MEV redistribution, no token, pure AVS use case |
| SwapBook | 7.5/10 | Sequencer | — | Off-chain orderbook matching via Othentic on EigenLayer, textbook fit |
| Poly Network | 7.2/10 | Bridge | $44.7M | 20+ chain bridge, classic validation need, high TVL revenue potential |
| Grvt Bridge | 7.0/10 | Bridge | $54.4M | Ethereum-native, $9.5K–$28.5K/yr operator revenue est., no competing infrastructure |
| Paradex Bridge | 7.0/10 | Bridge | $31.6M | Ethereum bridge for perps DEX, no own validator set, active development |
| Mezo Bridge | 7.0/10 | Bridge | $20.4M | Bitcoin-Ethereum bridge, dual staking model not yet locked in |
| Morph Bridge | 7.0/10 | Bridge | $15.6M | L2 bridge, EigenLayer integration not committed, actively shipping |
| Fuel Bridge | 7.0/10 | Bridge | $10.4M | Fuel Ignition-Ethereum, no own validator infrastructure |
| Boltz | 7.1/10 | Bridge | $251K | Non-custodial BTC bridge on Arbitrum, small team, low TVL limits own validator economics |

Turkey seeds scored in the B range — BiLira and DigiliraPAY both flagged as genuine payment attestation AVS candidates with no competing validator infrastructure and no token.

## Stack

- Python 3.12
- Anthropic Claude (claude-opus-4-5) for enrichment
- DeFiLlama public API (no key needed)
- GitHub API via PyGithub
- Runs weekly via scheduler on Railway

## Run it

```bash
git clone <repo>
cd avs-discovery-agent
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Add ANTHROPIC_API_KEY and GITHUB_TOKEN

python3 main.py        # run once
python3 scheduler.py   # run weekly
```

First run makes ~140 Claude API calls (~$0.15). Every subsequent run loads from cache and only calls Claude for new protocols.

## Project structure

```
main.py                  # pipeline orchestrator
scoring.py               # scoring framework with disqualifier layer
enrichment.py            # Claude integration + result caching
analysis.py              # why-now signals, revenue estimates, risk flags
seeds.py                 # manually curated Turkey/emerging market projects
scheduler.py             # weekly runner
sources/
  github_source.py       # DeFiLlama + GitHub data fetching
output/
  enrichment_cache.json  # cached Claude calls
  results_YYYYMMDD.json  # full scored results
```
