import requests
import os
import time
from github import Github
from datetime import datetime, timedelta


# ─────────────────────────────────────────
# DEFILLAMA SOURCE
# ─────────────────────────────────────────

def fetch_defillama_projects() -> list[dict]:
    """
    Fetch protocols from DeFiLlama public API.
    No API key needed. Returns real deployed projects with TVL data.
    """
    projects = []

    try:
        resp = requests.get('https://api.llama.fi/protocols', timeout=15)
        resp.raise_for_status()
        protocols = resp.json()
        print(f"    DeFiLlama: {len(protocols)} total protocols")

        avs_relevant_categories = {
            'Bridge', 'Oracle', 'Cross Chain', 'RWA',
            'Liquid Staking', 'Restaking', 'Data Availability',
            'Sequencer', 'Interoperability'
        }

        evm_chains = {'Ethereum', 'Base', 'Arbitrum', 'Optimism', 'Polygon'}

        for protocol in protocols:
            tvl = protocol.get('tvl') or 0
            category = protocol.get('category', '')
            chains = protocol.get('chains', [])

            if tvl > 100_000_000:   # giants don't need EigenLayer
                continue
            if tvl < 100_000:       # dust — not real projects
                continue
            if category not in avs_relevant_categories:
                continue
            if not any(c in evm_chains for c in chains):
                continue

            projects.append({
                'source': 'defillama',
                'name': protocol.get('name', ''),
                'description': (
                    f"{category} protocol on {', '.join(chains[:3])}. "
                    f"TVL: ${tvl:,.0f}. "
                    f"{protocol.get('description') or ''}"
                ),
                'website': protocol.get('url', ''),
                'github_url': protocol.get('github', ''),
                'github_stars': None,
                'github_commits_last_90d': None,
                'is_open_source': bool(protocol.get('github')),
                'raw_readme': protocol.get('description') or '',
                'topics': [category.lower()],
                'tvl_usd': tvl,
                'chains': chains,
            })

        print(f"    DeFiLlama: {len(projects)} after filtering")

    except Exception as e:
        print(f"    DeFiLlama fetch failed: {e}")

    return projects


# ─────────────────────────────────────────
# GITHUB SOURCE 
# ─────────────────────────────────────────

def fetch_github_avs_projects() -> list[dict]:
    """
    Two-pronged GitHub search:
    1. Broad queries — find projects that NEED validators but don't mention EigenLayer
    2. Narrow queries — find projects already building in the EigenLayer ecosystem
    """
    g = Github(os.getenv('GITHUB_TOKEN'))
    projects = []
    seen = set()

    broad_queries = [
        'decentralized oracle ethereum mainnet created:>2024-06-01',
        'cross-chain bridge validator ethereum created:>2024-06-01',
        'data availability ethereum rollup created:>2024-06-01',
        'decentralized sequencer rollup ethereum created:>2024-06-01',
        'oracle network validator ethereum created:>2024-06-01',
        'ethereum shared security protocol created:>2024-06-01',
    ]

    narrow_queries = [
    'eigenlayer AVS operator language:Solidity stars:>2',
    'restaking shared security ethereum language:Solidity stars:>2',
    'actively validated service ethereum language:Solidity stars:>2',
    'AVS eigenlayer integration created:>2025-01-01',
]

    def process_query(query, max_per_query, sort='updated'):
        count = 0
        try:
            results = g.search_repositories(query, sort=sort, order='desc')
            for repo in results:
                if count >= max_per_query:
                    break
                if repo.full_name in seen:
                    continue
                # Skip repos with no description
                if not repo.description:
                    continue
                # Skip obvious noise
                if repo.stargazers_count == 0 and repo.forks_count == 0:
                    continue

                seen.add(repo.full_name)
                count += 1

                print(f"      GitHub: {repo.full_name} ({repo.stargazers_count}★)")

                # Commit count safely
                since = datetime.now() - timedelta(days=90)
                try:
                    commit_sample = list(repo.get_commits(since=since)[:50])
                    commits = len(commit_sample)
                except Exception:
                    commits = 0

                projects.append({
                    'source': 'github',
                    'name': repo.name,
                    'description': repo.description or '',
                    'github_url': repo.html_url,
                    'website': repo.homepage,
                    'github_stars': repo.stargazers_count,
                    'github_commits_last_90d': commits,
                    'is_open_source': not repo.private,
                    'raw_readme': _get_readme(repo),
                    'topics': repo.get_topics(),
                    'tvl_usd': None,
                    'chains': [],
                })

            time.sleep(2)  # respect rate limits between queries

        except Exception as e:
            print(f"      Query failed: {query[:50]} — {e}")

    print("    GitHub broad queries (projects that need validators)...")
    for query in broad_queries:
        process_query(query, max_per_query=5, sort='updated')

    print("    GitHub narrow queries (EigenLayer ecosystem)...")
    for query in narrow_queries:
        process_query(query, max_per_query=8, sort='stars')

    return projects


def _get_readme(repo) -> str:
    try:
        readme = repo.get_readme()
        return readme.decoded_content.decode('utf-8')[:3000]
    except Exception:
        return ''


# ─────────────────────────────────────────
# COMBINED ENTRY POINT
# ─────────────────────────────────────────

def fetch_github_projects(max_results=50) -> list[dict]:
    """
    Main entry point — combines DeFiLlama + GitHub.
    Called by main.py as a single source.
    """
    all_projects = []

    print("  Fetching from DeFiLlama...")
    defillama = fetch_defillama_projects()
    all_projects.extend(defillama)

    print("  Fetching from GitHub...")
    github = fetch_github_avs_projects()
    all_projects.extend(github)

    print(f"  Combined: {len(all_projects)} projects "
          f"({len(defillama)} DeFiLlama + {len(github)} GitHub)")

    return all_projects