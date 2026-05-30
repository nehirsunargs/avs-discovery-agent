import anthropic
import json
import os
import re
import requests
from datetime import datetime, timedelta
from scoring import ProjectSignals

client = anthropic.Anthropic()

ANALYSIS_CACHE_FILE = 'output/analysis_cache.json'

def _load_cache() -> dict:
    if os.path.exists(ANALYSIS_CACHE_FILE):
        with open(ANALYSIS_CACHE_FILE, 'r') as f:
            return json.load(f)
    return {}

def _save_cache(cache: dict):
    os.makedirs('output', exist_ok=True)
    with open(ANALYSIS_CACHE_FILE, 'w') as f:
        json.dump(cache, f, indent=2)


# ─────────────────────────────────────────
# OPTION 1: WHY NOW SIGNAL DETECTOR
# ─────────────────────────────────────────

def detect_why_now_signals(signals: ProjectSignals) -> dict:
    """
    Checks real-time signals that indicate a project is actively
    thinking about security/validators right now.
    """
    why_now = {
        'signals': [],
        'urgency': 'low',  # low / medium / high
    }

    # Signal 1: GitHub commit spike
    if signals.github_commits_last_90d and signals.github_commits_last_90d > 100:
        why_now['signals'].append(
            f"Active development: {signals.github_commits_last_90d} commits in last 90 days"
        )

    # Signal 2: Check GitHub for recent security/validator related issues or PRs
    if signals.github_url and 'github.com' in (signals.github_url or ''):
        github_signals = _check_github_recent_activity(signals.github_url)
        why_now['signals'].extend(github_signals)

    # Signal 3: Recently launched (high momentum window)
    if signals.is_pre_launch is True:
        why_now['signals'].append(
            "Pre-launch: actively designing security architecture — ideal time to integrate"
        )

    # Signal 4: Small TVL but growing category
    if signals.tvl_comparable_usd and signals.tvl_comparable_usd < 10_000_000:
        if signals.validation_type in ['bridge', 'oracle']:
            why_now['signals'].append(
                f"Early stage {signals.validation_type} with ${signals.tvl_comparable_usd:,.0f} TVL — "
                f"security decisions not yet locked in"
            )

    # Signal 5: Check job listings via GitHub topics/readme keywords
    job_signal = _check_for_validator_hiring(signals)
    if job_signal:
        why_now['signals'].append(job_signal)

    # Set urgency based on signal count and type
    if len(why_now['signals']) >= 3:
        why_now['urgency'] = 'high'
    elif len(why_now['signals']) >= 1:
        why_now['urgency'] = 'medium'

    if not why_now['signals']:
        why_now['signals'].append("No strong timing signals detected — standard outreach timing")

    return why_now


def _check_github_recent_activity(github_url: str) -> list[str]:
    """Check GitHub API for recent security/validator related activity."""
    signals = []
    try:
        # Extract owner/repo from URL
        parts = github_url.rstrip('/').split('/')
        if len(parts) < 2:
            return signals
        owner, repo = parts[-2], parts[-1]

        headers = {}
        if os.getenv('GITHUB_TOKEN'):
            headers['Authorization'] = f"token {os.getenv('GITHUB_TOKEN')}"

        # Check recent issues for security/validator keywords
        issues_url = f"https://api.github.com/repos/{owner}/{repo}/issues"
        resp = requests.get(
            issues_url,
            headers=headers,
            params={'state': 'open', 'per_page': 20},
            timeout=8
        )

        if resp.status_code == 200:
            issues = resp.json()
            security_keywords = [
                'validator', 'security', 'decentralize',
                'consensus', 'operator', 'staking', 'avs'
            ]
            for issue in issues:
                title = (issue.get('title') or '').lower()
                if any(kw in title for kw in security_keywords):
                    created = issue.get('created_at', '')[:10]
                    signals.append(
                        f"Open GitHub issue: '{issue['title'][:60]}' (opened {created})"
                    )
                    break  # just flag one, don't spam

        # Check recent releases
        releases_url = f"https://api.github.com/repos/{owner}/{repo}/releases"
        resp = requests.get(
            releases_url,
            headers=headers,
            params={'per_page': 3},
            timeout=8
        )

        if resp.status_code == 200:
            releases = resp.json()
            if releases:
                latest = releases[0]
                published = latest.get('published_at', '')[:10]
                # Check if published in last 30 days
                if published:
                    try:
                        pub_date = datetime.strptime(published, '%Y-%m-%d')
                        days_ago = (datetime.now() - pub_date).days
                        if days_ago <= 30:
                            signals.append(
                                f"Recent release {days_ago} days ago: "
                                f"'{latest.get('name', 'unnamed')[:40]}' — actively shipping"
                            )
                    except Exception:
                        pass

    except Exception:
        pass  

    return signals


def _check_for_validator_hiring(signals: ProjectSignals) -> str | None:
    """
    Check if project description or README mentions hiring
    for validator/security related roles.
    """
    keywords = [
        'hiring', 'we\'re hiring', 'join our team',
        'looking for', 'node operator', 'validator engineer',
        'open positions', 'careers'
    ]
    security_keywords = [
        'validator', 'security engineer', 'protocol engineer',
        'consensus', 'cryptography', 'blockchain engineer'
    ]

    text = (
        (signals.description or '') + ' ' +
        (signals.docs_text or '')
    ).lower()

    has_hiring = any(kw in text for kw in keywords)
    has_security_role = any(kw in text for kw in security_keywords)

    if has_hiring and has_security_role:
        return "README/docs mention hiring for security/validator roles — actively building this infrastructure"

    return None


# ─────────────────────────────────────────
# OPTION 2: AVS REVENUE ESTIMATOR
# ─────────────────────────────────────────

# Comparable AVS fee rates based on existing AVSs and bridge/oracle economics
AVS_FEE_BENCHMARKS = {
    'bridge': {
        'operator_fee_bps': 5,      # 5 bps of secured TVL annually
        'description': 'bridge validation fee comparables (LayerZero, Axelar operator economics)'
    },
    'oracle': {
        'operator_fee_bps': 3,
        'description': 'oracle network fee comparables (Chainlink node operator economics)'
    },
    'DA': {
        'operator_fee_bps': 2,
        'description': 'data availability fee comparables (EigenDA pricing)'
    },
    'sequencer': {
        'operator_fee_bps': 4,
        'description': 'sequencer validation comparables (decentralized sequencer projects)'
    },
    'payment': {
        'operator_fee_bps': 4,
        'description': 'payment attestation comparables (cross-border settlement)'
    },
    'other': {
        'operator_fee_bps': 3,
        'description': 'general AVS fee estimate'
    },
}

def estimate_avs_revenue(signals: ProjectSignals, score: dict) -> dict:
    """
    Estimates annual fee revenue this project would generate for
    EigenLayer operators if it became an AVS.
    Based on TVL, validation type, and comparable fee rates.
    """

    validation_type = signals.validation_type or 'other'
    benchmark = AVS_FEE_BENCHMARKS.get(validation_type, AVS_FEE_BENCHMARKS['other'])

    # Use actual TVL if available, otherwise estimate from score
    if signals.tvl_comparable_usd and signals.tvl_comparable_usd > 0:
        tvl = signals.tvl_comparable_usd
        tvl_source = "actual TVL"
    else:
        # Estimate TVL from traction score
        traction = score['components'].get('traction_potential', 5)
        tvl_estimates = {10: 200_000_000, 9: 100_000_000, 8: 50_000_000,
                        7: 20_000_000, 6: 10_000_000, 5: 5_000_000,
                        4: 2_000_000, 3: 1_000_000, 2: 500_000, 1: 100_000}
        tvl = tvl_estimates.get(traction, 5_000_000)
        tvl_source = "estimated from traction signals"

    fee_bps = benchmark['operator_fee_bps']

    # Base revenue estimate
    base_revenue = (tvl * fee_bps) / 10000

    # Apply score multiplier — higher scoring projects more likely to
    # attract restakers, generating more actual revenue
    score_multiplier = score['total'] / 10.0
    adjusted_revenue = base_revenue * score_multiplier

    # Give a range: conservative (0.5x) to optimistic (1.5x)
    low_estimate = adjusted_revenue * 0.5
    high_estimate = adjusted_revenue * 1.5

    # Estimate restaked ETH this project might attract
    # Rough rule: bridges attract ~2x their TVL in restaked ETH for security
    # Oracles attract ~1x, others ~0.5x
    security_multipliers = {'bridge': 2.0, 'oracle': 1.0, 'DA': 1.5,
                           'sequencer': 1.5, 'payment': 1.0, 'other': 0.75}
    security_mult = security_multipliers.get(validation_type, 0.75)
    restaked_eth_est = tvl * security_mult

    return {
        'low_usd': round(low_estimate),
        'high_usd': round(high_estimate),
        'restaked_eth_est_usd': round(restaked_eth_est),
        'tvl_used': tvl,
        'tvl_source': tvl_source,
        'fee_bps': fee_bps,
        'benchmark_description': benchmark['description'],
        'formatted': (
            f"Est. ${low_estimate:,.0f}–${high_estimate:,.0f}/year to operators "
            f"({fee_bps}bps of ${tvl:,.0f} TVL, {benchmark['description']}). "
            f"Could attract ~${restaked_eth_est:,.0f} in restaked ETH."
        )
    }


# ─────────────────────────────────────────
# OPTION 3: RISK FLAG LAYER
# ─────────────────────────────────────────

def generate_risk_flags(signals: ProjectSignals, score: dict) -> dict:
    """
    Identifies specific reasons this project might fail as an AVS
    or resist EigenLayer adoption. Honest downside analysis.
    """
    flags = []
    severity_counts = {'high': 0, 'medium': 0, 'low': 0}

    # Risk 1: Already has own token = own staking path
    if signals.has_own_token is True:
        flags.append({
            'severity': 'high',
            'flag': 'Has own token',
            'implication': 'May prefer native token staking over EigenLayer — '
                          'reduces economic incentive to adopt AVS model'
        })
        severity_counts['high'] += 1

    # Risk 2: Already has established validator set
    bootstrap_score = score['components'].get('bootstrap_difficulty', 5)
    if bootstrap_score <= 3:
        flags.append({
            'severity': 'high',
            'flag': 'Existing validator infrastructure',
            'implication': 'Already bootstrapped own validator set — '
                          'switching costs high, adoption unlikely without strong incentive'
        })
        severity_counts['high'] += 1

    # Risk 3: Non-EVM chain components
    if signals.chain_alignment == 'other':
        flags.append({
            'severity': 'high',
            'flag': 'Non-EVM primary chain',
            'implication': 'EigenLayer is Ethereum-native — '
                          'integration complexity very high for non-EVM protocols'
        })
        severity_counts['high'] += 1
    elif signals.chain_alignment == 'evm-compatible':
        flags.append({
            'severity': 'low',
            'flag': 'EVM-compatible but not Ethereum mainnet',
            'implication': 'Integration possible but requires cross-chain coordination'
        })
        severity_counts['low'] += 1

    # Risk 4: Very low TVL = limited security budget
    if signals.tvl_comparable_usd and signals.tvl_comparable_usd < 1_000_000:
        flags.append({
            'severity': 'medium',
            'flag': f'Very low TVL (${signals.tvl_comparable_usd:,.0f})',
            'implication': 'Limited budget to pay AVS operator fees — '
                          'may not sustain meaningful restaker economics'
        })
        severity_counts['medium'] += 1

    # Risk 5: Inactive development
    if signals.github_commits_last_90d is not None and signals.github_commits_last_90d < 5:
        flags.append({
            'severity': 'high',
            'flag': f'Low GitHub activity ({signals.github_commits_last_90d} commits/90d)',
            'implication': 'Project may be inactive or abandoned — '
                          'integration effort not worth pursuing'
        })
        severity_counts['high'] += 1

    # Risk 6: No clear validation need
    if signals.needs_validator_set is False:
        flags.append({
            'severity': 'high',
            'flag': 'No clear validator requirement',
            'implication': 'Protocol operates via smart contracts alone — '
                          'no natural AVS use case identified'
        })
        severity_counts['high'] += 1

    # Risk 7: Already uses a competing security system
    desc_lower = (signals.description or '').lower()
    readme_lower = (signals.docs_text or '').lower()
    combined = desc_lower + ' ' + readme_lower

    competing_systems = {
        'symbiotic': 'Uses Symbiotic (direct EigenLayer competitor)',
        'babylon': 'Uses Babylon Bitcoin staking (different security model)',
        'karak': 'Uses Karak (direct EigenLayer competitor)',
        'layerzero': 'Uses LayerZero security (own DVN model)',
        'wormhole': 'Uses Wormhole guardians (own validator set)',
        'axelar': 'Secured by Axelar validators (own staking system)',
    }

    for keyword, description in competing_systems.items():
        if keyword in combined:
            flags.append({
                'severity': 'medium',
                'flag': description,
                'implication': 'Already committed to alternative security — '
                              'switching cost and political resistance likely'
            })
            severity_counts['medium'] += 1
            break  # one competing system flag is enough

    # Risk 8: Known security incidents
    incident_keywords = ['exploit', 'hack', 'breach', 'vulnerability', 'attack']
    if any(kw in combined for kw in incident_keywords):
        flags.append({
            'severity': 'medium',
            'flag': 'Prior security incident mentioned in docs',
            'implication': 'May be actively rebuilding own security infrastructure — '
                          'could be opportunity or could mean they are skeptical of external solutions'
        })
        severity_counts['medium'] += 1

    # Overall risk rating
    if severity_counts['high'] >= 2:
        overall_risk = 'HIGH'
    elif severity_counts['high'] == 1 or severity_counts['medium'] >= 2:
        overall_risk = 'MEDIUM'
    else:
        overall_risk = 'LOW'

    # One-line verdict
    avs_score = score['total']
    if avs_score >= 7.0 and overall_risk == 'LOW':
        verdict = "Strong candidate — high need, low adoption barriers"
    elif avs_score >= 7.0 and overall_risk == 'MEDIUM':
        verdict = "Good candidate with manageable friction — worth pursuing"
    elif avs_score >= 7.0 and overall_risk == 'HIGH':
        verdict = "High technical fit but significant adoption barriers — longer sales cycle"
    elif avs_score >= 5.5 and overall_risk == 'LOW':
        verdict = "Moderate candidate — fit is real but not urgent for them"
    elif avs_score >= 5.5 and overall_risk == 'MEDIUM':
        verdict = "Marginal candidate — monitor but don't prioritize"
    else:
        verdict = "Weak candidate — low fit or high barriers"

    return {
        'flags': flags,
        'severity_counts': severity_counts,
        'overall_risk': overall_risk,
        'verdict': verdict,
        'flag_count': len(flags),
    }


# ─────────────────────────────────────────
# COMBINED ANALYSIS
# ─────────────────────────────────────────

def analyze_project(signals: ProjectSignals, score: dict) -> dict:
    """
    Full analysis combining all three lenses.
    Replaces the outreach drafter entirely.
    Only runs for Grade A and B projects.
    """
    cache = _load_cache()
    cache_key = f"analysis_{signals.name.strip().lower()}"

    if cache_key in cache:
        return cache[cache_key]

    result = {
        'why_now': detect_why_now_signals(signals),
        'revenue_estimate': estimate_avs_revenue(signals, score),
        'risk_analysis': generate_risk_flags(signals, score),
    }

    cache[cache_key] = result
    _save_cache(cache)

    return result


def format_analysis_for_output(analysis: dict) -> str:
    """
    Formats the three-part analysis into a clean readable string
    for the digest output.
    """
    why_now = analysis['why_now']
    revenue = analysis['revenue_estimate']
    risk = analysis['risk_analysis']

    lines = []

    # Why Now
    urgency_emoji = {'high': '🔴', 'medium': '🟡', 'low': '⚪'}
    lines.append(
        f"  WHY NOW ({urgency_emoji.get(why_now['urgency'], '⚪')} "
        f"{why_now['urgency'].upper()} urgency):"
    )
    for signal in why_now['signals'][:3]:
        lines.append(f"    • {signal}")

    # Revenue
    lines.append(f"  REVENUE POTENTIAL:")
    lines.append(f"    • {revenue['formatted']}")

    # Risk
    risk_emoji = {'HIGH': '🔴', 'MEDIUM': '🟡', 'LOW': '🟢'}
    lines.append(
        f"  RISK ({risk_emoji.get(risk['overall_risk'], '⚪')} "
        f"{risk['overall_risk']}):"
    )
    for flag in risk['flags'][:3]:
        sev_emoji = {'high': '🔴', 'medium': '🟡', 'low': '⚪'}
        lines.append(
            f"    • {sev_emoji.get(flag['severity'], '⚪')} "
            f"{flag['flag']}: {flag['implication']}"
        )

    # Verdict
    lines.append(f"  VERDICT: {risk['verdict']}")

    return '\n'.join(lines)