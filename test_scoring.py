from scoring import ProjectSignals, score_project

def test_and_print(signals: ProjectSignals, expected_grade: str, notes: str):
    score = score_project(signals)
    
    status = "✅" if score['grade'] == expected_grade else "❌"
    print(f"\n{status} {signals.name}")
    print(f"   Expected: {expected_grade} | Got: {score['grade']} ({score['total']}/10)")
    print(f"   Notes: {notes}")
    
    if score.get('disqualified'):
        print(f"   ⛔ Disqualified: {score['disqualify_reason']}")
        return  # no need to print breakdown for disqualified projects
        
    print(f"   Breakdown:")
    for component, value in score['components'].items():
        weight = score['weights'][component]
        contribution = round(value * weight, 2)
        print(f"     {component:<25} {value}/10  (weight {int(weight*100)}%  → {contribution})")
        
# ============================================================
# SHOULD SCORE HIGH (Grade A) — clear AVS candidates
# ============================================================

bilira = ProjectSignals(
    name="BiLira",
    description="Turkish lira-backed stablecoin on Ethereum. Full reserve 1:1 backed. Cross-border payment rails for Turkish SMEs.",
    needs_validator_set=True,        # needs attestation for cross-border settlement
    validation_type="oracle",        # price feed + payment attestation
    has_own_token=False,             # no validator token, uses TRY backing
    chain_alignment="ethereum",      # ERC-20 native
    is_open_source=True,
    funding_usd=2_000_000,           # estimated small seed
    github_stars=45,
    github_commits_last_90d=30,
    team_size=8,
    is_pre_launch=False,             # live but expanding
    handles_user_funds=True,         # holds TRY reserves
    is_bridge_or_oracle=False,
    tvl_comparable_usd=50_000_000,   # comparable stablecoin protocols
)

new_bridge = ProjectSignals(
    name="HyperspeedBridge",
    description="Cross-chain bridge for moving assets between Ethereum and new L2s. Pre-launch, seed funded.",
    needs_validator_set=True,
    validation_type="bridge",
    has_own_token=False,             # no token yet
    chain_alignment="ethereum",
    is_open_source=True,
    funding_usd=3_000_000,
    github_stars=120,
    github_commits_last_90d=200,
    team_size=5,
    is_pre_launch=True,              # sweet spot
    handles_user_funds=True,         # bridges hold funds in transit
    is_bridge_or_oracle=True,        # highest security need category
    tvl_comparable_usd=500_000_000,
)

new_oracle = ProjectSignals(
    name="RealDataOracle",
    description="Decentralized oracle network bringing real-world data on-chain for DeFi protocols. Pre-launch.",
    needs_validator_set=True,
    validation_type="oracle",
    has_own_token=False,
    chain_alignment="ethereum",
    is_open_source=True,
    funding_usd=1_500_000,
    github_stars=80,
    github_commits_last_90d=150,
    team_size=4,
    is_pre_launch=True,
    handles_user_funds=False,
    is_bridge_or_oracle=True,
    tvl_comparable_usd=200_000_000,
)

# ============================================================
# SHOULD SCORE LOW (Grade C or D) — poor AVS candidates
# ============================================================

ethereum_itself = ProjectSignals(
    name="Ethereum Core",
    description="Ethereum is a decentralized blockchain with its own massive validator set of 1M+ validators.",
    needs_validator_set=False,       # HAS its own — the biggest one
    validation_type=None,
    has_own_token=True,              # ETH
    chain_alignment="ethereum",
    is_open_source=True,
    funding_usd=None,
    github_stars=50000,
    github_commits_last_90d=500,
    team_size=500,
    is_pre_launch=False,
    handles_user_funds=True,
    is_bridge_or_oracle=False,
    tvl_comparable_usd=50_000_000_000,
)

nft_marketplace = ProjectSignals(
    name="PixelArt NFT Market",
    description="NFT marketplace for digital art. Users can buy, sell, and trade NFTs using ETH.",
    needs_validator_set=False,       # no validation needed, just smart contracts
    validation_type=None,
    has_own_token=True,              # marketplace token
    chain_alignment="ethereum",
    is_open_source=False,
    funding_usd=500_000,
    github_stars=20,
    github_commits_last_90d=15,
    team_size=3,
    is_pre_launch=False,
    handles_user_funds=False,        # non-custodial marketplace
    is_bridge_or_oracle=False,
    tvl_comparable_usd=1_000_000,
)

solana_only_defi = ProjectSignals(
    name="SolSwap DEX",
    description="Decentralized exchange built natively on Solana. Uses Solana's validator set for consensus.",
    needs_validator_set=True,       # uses Solana's validators
    validation_type=None,
    has_own_token=True,
    chain_alignment="other",         # Solana, not EVM
    is_open_source=True,
    funding_usd=5_000_000,
    github_stars=300,
    github_commits_last_90d=100,
    team_size=12,
    is_pre_launch=False,
    handles_user_funds=True,
    is_bridge_or_oracle=False,
    tvl_comparable_usd=100_000_000,
)

# ============================================================
# BORDERLINE (Grade B) — interesting but not obvious
# ============================================================

well_funded_with_token = ProjectSignals(
    name="BigChainOracle",
    description="Oracle network with its own staking token. Large team, Series A funded, already has 50 node operators.",
    needs_validator_set=True,        # yes but already has one
    validation_type="oracle",
    has_own_token=True,              # has own staking token — reduces need
    chain_alignment="evm-compatible",
    is_open_source=True,
    funding_usd=20_000_000,          # well funded
    github_stars=800,
    github_commits_last_90d=300,
    team_size=35,                    # big team, can maintain infra
    is_pre_launch=False,
    handles_user_funds=False,
    is_bridge_or_oracle=True,
    tvl_comparable_usd=300_000_000,
)

# ============================================================
# RUN ALL TESTS
# ============================================================

print("=" * 60)
print("AVS SCORING TEST SUITE")
print("=" * 60)

print("\n--- SHOULD BE GRADE A (strong AVS candidates) ---")
test_and_print(bilira, "A", "Turkish stablecoin, small team, needs payment attestation, EVM native")
test_and_print(new_bridge, "A", "Pre-launch bridge, no token, tiny team, highest security need category")
test_and_print(new_oracle, "A", "Pre-launch oracle, no token, tiny team")

print("\n--- SHOULD BE GRADE C/D (poor AVS candidates) ---")
test_and_print(ethereum_itself, "D", "Already has the world's largest validator set")
test_and_print(nft_marketplace, "D", "No validation needed, just smart contracts")
test_and_print(solana_only_defi, "C", "Wrong chain, has own validators via Solana")

print("\n--- SHOULD BE GRADE B (borderline) ---")
test_and_print(well_funded_with_token, "B", "Needs validation but already has own staking token and big team")

print("\n" + "=" * 60)
print("If grades don't match expected, tune weights in scoring.py")
print("=" * 60)