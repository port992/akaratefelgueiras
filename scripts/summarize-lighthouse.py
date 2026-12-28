#!/usr/bin/env python3
"""Extract compact, query-string-free evidence from Lighthouse workflow artifacts.

Unzip lighthouse-mobile and lighthouse-desktop into a common parent directory.
Run: python scripts/summarize-lighthouse.py <parent> --output <summary.json>
"""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from statistics import median
from urllib.parse import urlsplit


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def safe_url(url):
    if url.startswith(('https://', 'http://')):
        parsed = urlsplit(url)
        return parsed.scheme + '://' + parsed.netloc + parsed.path
    return 'inline CSS' if url.startswith(':root') else 'unattributed'


def select(item, *keys):
    return {k: item[k] for k in keys if k in item}


def resource(item):
    return dict(select(item, 'transferSize', 'resourceSize', 'networkRequestTime',
                       'networkEndTime', 'statusCode', 'resourceType'),
                url=safe_url(item['url']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = {'schema_version': 1, 'profiles': {}}
    hashes = set()
    for profile in ('mobile', 'desktop'):
        directory = args.directory / ('lighthouse-' + profile)
        before, after = (sha(directory / f'boot-{part}.js') for part in ('before', 'after'))
        if before != after:
            raise ValueError(f'Bootloader changed during {profile} measurement')
        hashes.add(before)
        runs = []
        for n in range(1, 4):
            path = directory / f'{profile}-{n}.json'
            trace_path = directory / f'{profile}-{n}-0.trace.json'
            log_path = directory / f'{profile}-{n}-0.devtoolslog.json'
            lr = json.loads(path.read_text())
            if lr.get('runtimeError') or lr['configSettings']['formFactor'] != profile:
                raise ValueError(f'Invalid report: {path}')
            audits = lr['audits']
            def details(name):
                return audits[name].get('details', {})
            def items(name):
                return details(name).get('items', [])
            def num(name):
                return audits[name]['numericValue']
            metrics = {k: num(k) for k in ('first-contentful-paint', 'largest-contentful-paint',
                'total-blocking-time', 'cumulative-layout-shift', 'speed-index',
                'total-byte-weight', 'mainthread-work-breakdown', 'bootup-time')}
            metrics['performance_score'] = lr['categories']['performance']['score'] * 100
            breakdown = items('lcp-breakdown-insight')
            node = next(x for x in breakdown if x['type'] == 'node')
            phases = next(x['items'] for x in breakdown if x['type'] == 'table')
            discovery = items('lcp-discovery-insight')[0]['items']
            # No query strings, screenshots, page snippets or raw analytics events.
            network = defaultdict(lambda: {'requests': 0, 'transfer_bytes': 0})
            selected = []
            for item in items('network-requests'):
                url = urlsplit(item['url'])
                p = url.path
                if url.hostname != urlsplit(lr['finalUrl']).hostname:
                    group = 'third_party'
                elif p.startswith('/_framework/'):
                    group = 'framework'
                elif p.startswith('/_content/MudBlazor/'):
                    group = 'mudblazor_static'
                elif item['resourceType'] == 'Image':
                    group = 'images'
                else:
                    group = 'other_first_party'
                network[group]['requests'] += 1
                network[group]['transfer_bytes'] += item['transferSize']
                if (p.startswith('/_framework/dotnet.') or 'MudBlazor' in p
                    or '/icudt_' in p or item['resourceType'] == 'Image'):
                    selected.append(resource(item))
            shifts = []
            trace = json.loads(trace_path.read_text())['traceEvents']
            for event in trace:
                data = event.get('args', {}).get('data', {})
                if event.get('name') == 'LayoutShift' and not data.get('had_recent_input', True):
                    shifts.append(dict(select(data, 'score', 'weighted_score_delta', 'is_main_frame',
                                              'impacted_nodes'), timestamp_us=event['ts']))
            metrics_debug = items('metrics')[0]
            cls_nodes = []
            for item in items('layout-shifts'):
                cls_nodes.append({'selector': item['node'].get('selector'), 'score': item['score'],
                    'possible_causes': [{'cause': x.get('cause'),
                        'selector': x.get('extra', {}).get('selector'),
                        'label': x.get('extra', {}).get('nodeLabel')}
                        for x in item.get('subItems', {}).get('items', [])]})
            opportunities = {}
            for name in ('unused-css-rules', 'unused-javascript', 'image-delivery-insight', 'render-blocking-insight'):
                opportunities[name] = {
                    'estimated_savings_bytes': details(name).get('overallSavingsBytes'),
                    'estimated_savings_ms': details(name).get('overallSavingsMs'),
                    'metric_savings_ms': audits[name].get('metricSavings'),
                    'items': [dict(select(x, 'totalBytes', 'wastedBytes', 'wastedPercent', 'wastedMs'),
                                   url=safe_url(x['url'])) for x in items(name)]}
            run = {
                'run': n, 'fetch_time': lr['fetchTime'], 'lighthouse_version': lr['lighthouseVersion'],
                'benchmark_index': lr['environment']['benchmarkIndex'],
                'config': select(lr['configSettings'], 'formFactor', 'throttlingMethod', 'throttling', 'screenEmulation'),
                'source_sha256': {'report': sha(path), 'trace': sha(trace_path), 'devtools_log': sha(log_path)},
                'metrics': metrics,
                'lcp': {'element': select(node, 'selector', 'nodeLabel', 'boundingRect'),
                    'discoverability': {k: v['value'] for k, v in discovery.items()},
                    'observed_phases_ms': {x['subpart']: x['duration'] for x in phases},
                    'metrics_debug': select(metrics_debug, 'timeToFirstByte', 'lcpLoadDelay',
                        'lcpLoadDuration', 'observedLargestContentfulPaint',
                        'observedLargestContentfulPaintTs', 'observedNavigationStartTs')},
                'network_groups': dict(network), 'selected_requests': selected,
                'longest_tasks': [dict(select(x, 'duration', 'startTime'), url=safe_url(x['url']))
                                  for x in items('long-tasks')[:5]],
                'main_thread_groups_ms': {x['group']: x['duration'] for x in items('mainthread-work-breakdown')},
                'layout_shift_events': shifts, 'layout_shift_audit': cls_nodes,
                'opportunities': opportunities,
                'third_parties': [select(x, 'entity', 'transferSize', 'mainThreadTime')
                                  for x in items('third-parties-insight')],
                'dom': select(details('dom-size-insight')['debugData'], 'totalElements', 'maxChildren', 'maxDepth')
            }
            runs.append(run)
        output['profiles'][profile] = {
            'environment': (directory / 'environment.txt').read_text().splitlines(),
            'boot_sha256': before, 'runs': runs,
            'median_metrics': {key: median(r['metrics'][key] for r in runs) for key in runs[0]['metrics']}
        }
    if len(hashes) != 1:
        raise ValueError('Profiles measured different bootloaders')
    args.output.write_text(json.dumps(output, indent=2, sort_keys=True) + '\n')


if __name__ == '__main__':
    main()
