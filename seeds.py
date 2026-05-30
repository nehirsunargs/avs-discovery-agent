SEED_PROJECTS = [
    {
        'source': 'manual_turkey',
        'name': 'BiLira',
        'description': (
            'Turkish lira-backed stablecoin on Ethereum ERC-20. '
            'Full reserve 1:1 backed. Enables Turkish users DeFi access '
            'without lira volatility. Expanding cross-border payment corridors '
            'between Turkey and Europe.'
        ),
        'website': 'https://bilira.co',
        'github_url': 'https://github.com/bilira-org',
        'raw_readme': (
            'BiLira is building stablecoin infrastructure for Turkey. '
            'Cross-border payment settlement between Turkish exporters and '
            'European buyers requires trusted attestation that payment '
            'conditions are met. Currently relies on centralized '
            'correspondent banks as intermediaries. No decentralized '
            'validation layer exists for these payment flows. '
            'Small team, no validator token, pre-expansion stage.'
        ),
        'github_stars': None,      
        'github_commits_last_90d': None,
        'tvl_usd': None,
        'chains': ['Ethereum'],
        'topics': ['stablecoin', 'payments', 'turkey', 'cross-border'],
    },
    {
        'source': 'manual_turkey',
        'name': 'DigiliraPAY',
        'description': (
            'Blockchain payment gateway where Turkish customers pay with '
            'crypto and merchants receive Turkish lira directly. '
            'Operates cross-border B2B payment corridors for Turkish SMEs '
            'exporting to Germany, Netherlands, and Gulf countries.'
        ),
        'website': None,
        'github_url': None,
        'raw_readme': (
            'Turkish SMEs face 3-5 day SWIFT settlement times and 2-4% FX '
            'spread on cross-border payments. DigiliraPAY uses crypto rails '
            'but still relies on centralized attestation for confirming '
            'payment conditions between Turkish exporters and foreign buyers. '
            'No token. Small team. Pre-scale. Needs decentralized payment '
            'attestation layer to replace trusted intermediary.'
        ),
        'github_stars': None,
        'github_commits_last_90d': None,
        'tvl_usd': None,
        'chains': ['Ethereum'],
        'topics': ['payments', 'turkey', 'cross-border', 'stablecoin'],
    },
    {
        'source': 'manual_turkey',
        'name': 'Paribu',
        'description': (
            'Turkey\'s largest crypto exchange. Recently acquired CoinMENA '
            'for $240M expanding into MENA. Building cross-border settlement '
            'infrastructure between Turkey and Middle East markets.'
        ),
        'website': 'https://paribu.com',
        'github_url': None,
        'raw_readme': (
            'Paribu processes the largest crypto volume in MENA region. '
            'Post-CoinMENA acquisition, building cross-border settlement '
            'between Turkey and Gulf countries. Settlement finality and '
            'cross-chain asset transfers between Turkish lira rails and '
            'Gulf stablecoin systems require trusted validation. '
            'No existing decentralized validation layer for these corridors.'
        ),
        'github_stars': None,
        'github_commits_last_90d': None,
        'tvl_usd': None,            # exchanges don't have TVL in the traditional sense
        'chains': ['Ethereum', 'Binance'],
        'topics': ['exchange', 'turkey', 'mena', 'cross-border', 'settlement'],
    },
]