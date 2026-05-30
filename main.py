import os
import json
from datetime import datetime
from dotenv import load_dotenv
load_dotenv()

from sources.github_source import fetch_github_projects
from enrichment import enrich_project
from scoring import score_project
from analysis import analyze_project, format_analysis_for_output

def run_pipeline():
    print(f"AVS Discovery Pipeline — {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")

    # Stage 1: Discovery
    print("[1/4] Fetching projects...")
    raw_projects = fetch_github_projects()

    from seeds import SEED_PROJECTS
    raw_projects.extend(SEED_PROJECTS)
    print(f"  + {len(SEED_PROJECTS)} manually seeded Turkey projects")

    # Deduplicate by name
    seen = set()
    unique = []
    for p in raw_projects:
        if p['name'] not in seen:
            seen.add(p['name'])
            unique.append(p)
    print(f"  {len(unique)} unique projects\n")

    # Stage 2: Enrichment
    print("[2/4] Enriching with Claude...")
    enriched = []
    for i, raw in enumerate(unique):
        print(f"  [{i+1}/{len(unique)}] {raw['name'][:40]}")
        try:
            signals = enrich_project(raw)
            if signals._is_relevant:
                enriched.append(signals)
        except Exception as e:
            print(f"    Failed: {e}")
    print(f"  {len(enriched)} relevant after filtering\n")

    # Stage 3: Scoring
    print("[3/4] Scoring...")
    scored = []
    for signals in enriched:
        score = score_project(signals)
        scored.append((signals, score))
    scored.sort(key=lambda x: x[1]['total'], reverse=True)

    # Stage 4: Output
    print("[4/4] Generating output...\n")
    os.makedirs('output', exist_ok=True)
    results = []

    for signals, score in scored:
        analysis = None
        if score['total'] >= 6.0:
            try:
                analysis = analyze_project(signals, score)
            except Exception:
                pass

        results.append({
        'name': signals.name,
        'score': score['total'],
        'grade': score['grade'],
        'validation_type': signals.validation_type,
        'chain_alignment': signals.chain_alignment,
        'is_pre_launch': signals.is_pre_launch,
        'tvl_usd': signals.tvl_comparable_usd,
        'website': signals.website,
        'github_url': signals.github_url,
        'avs_reasoning': signals._avs_fit_reasoning,
        'confidence': signals._confidence,
        'analysis': analysis,
        'score_breakdown': score['components'],
    })

    # Save JSON
    timestamp = datetime.now().strftime('%Y%m%d_%H%M')
    outfile = f'output/results_{timestamp}.json'
    with open(outfile, 'w') as f:
        json.dump(results, f, indent=2)

    # Print summary
    print("=" * 60)
    print("AVS OPPORTUNITY DIGEST")
    print("=" * 60)

    for grade in ['A', 'B']:
        grade_results = [r for r in results if r['grade'] == grade]
        if not grade_results:
            continue
        emoji = "🟢" if grade == 'A' else "🟡"
        print(f"\n{emoji} Grade {grade} ({len(grade_results)} projects):")
        for r in grade_results:
            tvl = f"${r['tvl_usd']:,.0f}" if r['tvl_usd'] else "N/A"
            print(f"\n  {r['name']} — {r['score']}/10 | TVL: {tvl}")
            print(f"  Type: {r['validation_type']} | Chain: {r['chain_alignment']}")
            print(f"  Why: {r['avs_reasoning']}")
            if r.get('analysis'):
                print(format_analysis_for_output(r['analysis']))

    print(f"\n\nFull results saved to {outfile}")
    return results

if __name__ == "__main__":
    run_pipeline()