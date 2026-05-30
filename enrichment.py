import anthropic
import json
import os
import re
from scoring import ProjectSignals

CACHE_FILE = 'output/enrichment_cache.json'

def _load_cache() -> dict:
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, 'r') as f:
            return json.load(f)
    return {}

def _save_cache(cache: dict):
    os.makedirs('output', exist_ok=True)
    with open(CACHE_FILE, 'w') as f:
        json.dump(cache, f, indent=2)

client = anthropic.Anthropic()

def enrich_project(raw_project: dict) -> ProjectSignals:
    """
    Takes raw scraped data, uses Claude to extract structured signals.
    Returns a ProjectSignals dataclass ready for scoring.
    Caches results so Claude is only called once per project.
    """

    cache = _load_cache()
    cache_key = raw_project.get('name', '').strip().lower()

    # ── Return cached result if exists ──────────────────────────
    if cache_key in cache:
        cached = cache[cache_key]
        signals = ProjectSignals(
            name=raw_project.get('name', ''),
            description=raw_project.get('description', ''),
            website=raw_project.get('website'),
            github_url=raw_project.get('github_url'),
            github_stars=raw_project.get('github_stars'),
            github_commits_last_90d=raw_project.get('github_commits_last_90d'),
            tvl_comparable_usd=raw_project.get('tvl_usd'),
            needs_validator_set=cached.get('needs_validator_set'),
            validation_type=cached.get('validation_type'),
            has_own_token=cached.get('has_own_token'),
            chain_alignment=cached.get('chain_alignment'),
            is_pre_launch=cached.get('is_pre_launch'),
            handles_user_funds=cached.get('handles_user_funds'),
            is_bridge_or_oracle=cached.get('is_bridge_or_oracle'),
            team_size=cached.get('estimated_team_size'),
        )
        signals._avs_fit_reasoning = cached.get('avs_fit_reasoning', '')
        signals._is_relevant = cached.get('is_relevant_crypto_protocol', True)
        signals._confidence = cached.get('confidence', 'low')
        return signals

    # ── Not cached — call Claude ─────────────────────────────────
    tvl = raw_project.get('tvl_usd')
    tvl_str = f"${tvl:,.0f}" if tvl else "unknown"

    context = f"""
Project Name: {raw_project.get('name', 'Unknown')}
Description: {raw_project.get('description', '')}
Categories/Topics: {raw_project.get('topics', [])}
Chains: {raw_project.get('chains', [])}
TVL: {tvl_str}
README/Docs excerpt:
{raw_project.get('raw_readme', '')[:2000]}
"""

    prompt = f"""You are an expert in blockchain infrastructure and EigenLayer's restaking protocol.

EigenLayer lets protocols inherit Ethereum's cryptoeconomic security instead of building their own validator set from scratch. 

Good AVS (Actively Validated Service) candidates:
- Need decentralized validation (oracles, bridges, DA layers, sequencers, payment attestation)
- Are on Ethereum or EVM-compatible chains
- Would struggle to bootstrap their own validator set (small team, early stage, no staking token)
- Handle user funds or provide trust-critical infrastructure

Bad AVS candidates:
- Already have their own large validator set
- Are just smart contracts with no off-chain validation needed
- Are on non-EVM chains with no Ethereum component
- Are wallets, analytics tools, or frontend apps

Analyze this project and extract structured signals.
If you cannot determine a value confidently from the provided text, use null — do not guess.

Project:
{context}

Respond ONLY with valid JSON, no markdown, no explanation:
{{
    "is_relevant_crypto_protocol": true/false,
    "needs_validator_set": true/false/null,
    "validation_type": "oracle"/"bridge"/"DA"/"sequencer"/"payment"/"other"/null,
    "has_own_token": true/false/null,
    "chain_alignment": "ethereum"/"evm-compatible"/"other"/null,
    "is_pre_launch": true/false/null,
    "handles_user_funds": true/false/null,
    "is_bridge_or_oracle": true/false/null,
    "estimated_team_size": number/null,
    "avs_fit_reasoning": "2-3 sentences on why this would or would not benefit from EigenLayer shared security",
    "confidence": "high"/"medium"/"low"
}}"""

    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}]
    )

    raw_text = response.content[0].text.strip()

    try:
        extracted = json.loads(raw_text)
    except json.JSONDecodeError:
        match = re.search(r'\{.*\}', raw_text, re.DOTALL)
        if match:
            try:
                extracted = json.loads(match.group())
            except Exception:
                extracted = {"is_relevant_crypto_protocol": False}
        else:
            extracted = {"is_relevant_crypto_protocol": False}

    # ── Save to cache before returning ──────────────────────────
    cache[cache_key] = {
        'needs_validator_set': extracted.get('needs_validator_set'),
        'validation_type': extracted.get('validation_type'),
        'has_own_token': extracted.get('has_own_token'),
        'chain_alignment': extracted.get('chain_alignment'),
        'is_pre_launch': extracted.get('is_pre_launch'),
        'handles_user_funds': extracted.get('handles_user_funds'),
        'is_bridge_or_oracle': extracted.get('is_bridge_or_oracle'),
        'estimated_team_size': extracted.get('estimated_team_size'),
        'avs_fit_reasoning': extracted.get('avs_fit_reasoning', ''),
        'is_relevant_crypto_protocol': extracted.get('is_relevant_crypto_protocol', True),
        'confidence': extracted.get('confidence', 'low'),
    }
    _save_cache(cache)

    # ── Build and return ProjectSignals ──────────────────────────
    signals = ProjectSignals(
        name=raw_project.get('name', ''),
        description=raw_project.get('description', ''),
        website=raw_project.get('website'),
        github_url=raw_project.get('github_url'),
        github_stars=raw_project.get('github_stars'),
        github_commits_last_90d=raw_project.get('github_commits_last_90d'),
        tvl_comparable_usd=raw_project.get('tvl_usd'),
        needs_validator_set=extracted.get('needs_validator_set'),
        validation_type=extracted.get('validation_type'),
        has_own_token=extracted.get('has_own_token'),
        chain_alignment=extracted.get('chain_alignment'),
        is_pre_launch=extracted.get('is_pre_launch'),
        handles_user_funds=extracted.get('handles_user_funds'),
        is_bridge_or_oracle=extracted.get('is_bridge_or_oracle'),
        team_size=extracted.get('estimated_team_size'),
    )

    signals._avs_fit_reasoning = extracted.get('avs_fit_reasoning', '')
    signals._is_relevant = extracted.get('is_relevant_crypto_protocol', True)
    signals._confidence = extracted.get('confidence', 'low')

    return signals