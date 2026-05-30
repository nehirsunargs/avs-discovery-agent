from dataclasses import dataclass
from typing import Optional

@dataclass
class ProjectSignals:
    # Identity
    name: str
    description: str
    website: Optional[str] = None
    github_url: Optional[str] = None
    twitter_url: Optional[str] = None
    
    # Technical signals
    needs_validator_set: Optional[bool] = None   # does their architecture require distributed validation?
    validation_type: Optional[str] = None         # oracle / bridge / DA / sequencer / other
    has_own_token: Optional[bool] = None          # own token = own staking = less need for EigenLayer
    chain_alignment: Optional[str] = None         # ethereum / evm-compatible / other
    is_open_source: Optional[bool] = None
    
    # Maturity signals
    funding_usd: Optional[float] = None           # total funding raised
    github_stars: Optional[int] = None
    github_commits_last_90d: Optional[int] = None
    twitter_followers: Optional[int] = None
    team_size: Optional[int] = None
    is_pre_launch: Optional[bool] = None          # pre-launch = sweet spot
    
    # Security need signals
    tvl_comparable_usd: Optional[float] = None   # TVL of similar protocols
    handles_user_funds: Optional[bool] = None     # high stakes = high security need
    is_bridge_or_oracle: Optional[bool] = None   # historically most exploited = high need
    
    # Raw text for LLM evaluation
    docs_text: Optional[str] = None
    whitepaper_text: Optional[str] = None


def check_disqualifiers(signals: ProjectSignals) -> tuple[bool, str]:
    """
    Returns (is_disqualified, reason).
    Some projects are categorically bad AVS candidates regardless of other signals.
    These should score D automatically.
    """
    
    # Disqualifier 1: explicitly doesn't need a validator set
    if signals.needs_validator_set == False:
        return True, "Project does not require decentralized validation"
    
    # Disqualifier 2: already has a massive validator set (they ARE the security layer)
    if (signals.github_stars and signals.github_stars > 10000 
        and signals.has_own_token == True 
        and signals.needs_validator_set == False):
        return True, "Project already has established validator infrastructure"
    
    return False, ""

def score_project(signals: ProjectSignals) -> dict:
    """
    Returns a score dict with component scores and total.
    All components 0-10. Total is weighted average.
    """
    scores = {}
    weights = {}
    
        # Check disqualifiers first
    disqualified, reason = check_disqualifiers(signals)
    if disqualified:
        return {
            'total': 2.0,  # floor score, not 0 — keeps ranking meaningful
            'grade': 'D',
            'components': {
                'security_need': 0,
                'bootstrap_difficulty': 0,
                'timing': 0,
                'ethereum_alignment': 0,
                'traction_potential': 0,
            },
            'weights': {
                'security_need': 0.30,
                'bootstrap_difficulty': 0.25,
                'timing': 0.20,
                'ethereum_alignment': 0.15,
                'traction_potential': 0.10,
            },
            'disqualified': True,
            'disqualify_reason': reason,
        }
    
    # 1. SECURITY NEED (weight: 30%)
    # Does this project genuinely need decentralized validation?
    security_need = 5  # default neutral
    if signals.is_bridge_or_oracle:
        security_need += 3  # bridges/oracles are highest-value AVS candidates
    if signals.handles_user_funds:
        security_need += 2
    if signals.validation_type in ['bridge', 'oracle']:
        security_need = min(10, security_need + 2)
    if signals.validation_type == 'DA':
        security_need += 1
    scores['security_need'] = min(10, security_need)
    weights['security_need'] = 0.30
    
    # 2. BOOTSTRAP DIFFICULTY (weight: 25%)
    # How hard would it be to build their own validator set?
    # Higher score = harder to bootstrap = better AVS candidate
    bootstrap_difficulty = 5
    if signals.team_size and signals.team_size < 10:
        bootstrap_difficulty += 2  # small team can't maintain validator infra
    if signals.funding_usd and signals.funding_usd < 5_000_000:
        bootstrap_difficulty += 2  # underfunded = can't afford own validators
    if signals.has_own_token == False:
        bootstrap_difficulty += 2  # no token = no staking = need EigenLayer
    if signals.has_own_token == True:
        bootstrap_difficulty -= 2  # own token = potential own staking
    scores['bootstrap_difficulty'] = min(10, max(0, bootstrap_difficulty))
    weights['bootstrap_difficulty'] = 0.25
    
    # 3. TIMING (weight: 20%)
    # Pre-launch projects are the sweet spot
    timing = 6
    if signals.is_pre_launch == True:
        timing += 4  # ideal: needs security before launch
    if signals.github_commits_last_90d and signals.github_commits_last_90d > 100:
        timing += 1  # actively building
    if signals.funding_usd and signals.funding_usd > 1_000_000:
        timing += 1  # has runway to actually build

    if signals.is_pre_launch is None:
        pass  # unknown — don't penalize
    elif signals.is_pre_launch == False:
        timing -= 1  # small penalty, not large — being live isn't bad

    scores['timing'] = min(10, timing)
    weights['timing'] = 0.20
    
    # 4. ETHEREUM ALIGNMENT (weight: 15%)
    # EigenLayer is Ethereum-native — EVM projects are natural fit
    alignment = 5
    if signals.chain_alignment == 'ethereum':
        alignment += 4
    elif signals.chain_alignment == 'evm-compatible':
        alignment += 2
    elif signals.chain_alignment == 'other':
        alignment -= 2
    if signals.is_open_source:
        alignment += 1
    scores['ethereum_alignment'] = min(10, max(0, alignment))
    weights['ethereum_alignment'] = 0.15
    
    # 5. TRACTION POTENTIAL (weight: 10%)
    # Proxy for how much restaked ETH they might attract
    traction = 5
    if signals.tvl_comparable_usd:
        if signals.tvl_comparable_usd > 1_000_000_000:
            traction += 4
        elif signals.tvl_comparable_usd > 100_000_000:
            traction += 2
        elif signals.tvl_comparable_usd > 10_000_000:
            traction += 1
    if signals.github_stars and signals.github_stars > 500:
        traction += 1
    scores['traction_potential'] = min(10, traction)
    weights['traction_potential'] = 0.10
    
    # Weighted total
    total = sum(scores[k] * weights[k] for k in scores)
    
    return {
        'total': round(total, 2),
        'components': scores,
        'weights': weights,
        'grade': 'A' if total >= 6.8 else 'B' if total >= 5.5 else 'C' if total >= 4.0 else 'D'
    }