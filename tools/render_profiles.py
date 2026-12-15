"""Expand the public rule files into standalone client configurations."""

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'
TEMPLATES = ROOT / 'templates'
GROUPS = {'ads': '广告', 'ai': 'AI', 'media': '流媒体', 'apple-cn': '苹果大陆', 'general': '代理'}
INCLUDE = re.compile(r'^( *)# include (ads|ai|media|apple-cn|general)\.list$', re.MULTILINE)
IP_TYPES = {'IP-CIDR', 'IP-CIDR6'}
RULE_TYPES = IP_TYPES | {'DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD', 'PROCESS-NAME', 'URL-REGEX'}


def read_rules(filename):
    return [
        row for line in (DOCS / filename).read_text(encoding='utf-8-sig').splitlines()
        if (row := line.strip()) and not row.startswith('#')
    ]


def group_rules(name):
    rules = read_rules(f'{name}.list')
    if not rules:
        raise ValueError(f'{name}.list is empty')
    extra = f'{name}-extra.list'
    if name == 'general' or (name == 'media' and (DOCS / extra).exists()):
        rules.extend(read_rules(extra))
    return list(dict.fromkeys(rules))


def with_policy(row, policy):
    kind, separator, body = row.partition(',')
    if not separator or not body or kind not in RULE_TYPES:
        raise ValueError(f'Unsupported public rule: {row}')
    if kind in IP_TYPES:
        address, *options = body.split(',')
        if not address or options not in ([], ['no-resolve']):
            raise ValueError(f'Invalid network rule: {row}')
        return ','.join((kind, address, policy, *options))
    if kind != 'URL-REGEX' and ',' in body:
        raise ValueError(f'Unexpected fields in public rule: {row}')
    return ','.join((kind, body, policy))


def render(filename, encoding, rules):
    template = (TEMPLATES / filename).read_text(encoding='utf-8')
    if [match[2] for match in INCLUDE.finditer(template)] != list(GROUPS):
        raise ValueError(f'{filename} must include all rule lists in policy order')
    if re.search(r'https?://|RULE-SET,|^rule-providers:', template, re.MULTILINE):
        raise ValueError(f'{filename} still contains a remote rule reference')
    mihomo = filename.endswith('.yaml')
    if mihomo and not re.search(r'^proxies: \[\]$', template, re.MULTILINE):
        raise ValueError('The public Mihomo template must have an empty proxy list')
    if not mihomo and re.search(r'^\[(General|Proxy)\]$', template, re.MULTILINE):
        raise ValueError('The public Shadowrocket template cannot define nodes or an update address')

    def expand(match):
        prefix, name = match.groups()
        rows = []
        for row in rules[name]:
            # Only Shadowrocket supports this rule type in the source lists.
            if mihomo and row.startswith('URL-REGEX,'):
                print(f'{filename}: skipped a Shadowrocket URL-REGEX from {name}.list')
                continue
            rule = with_policy(row, GROUPS[name])
            rows.append(f'{prefix}- {json.dumps(rule, ensure_ascii=False)}' if mihomo else rule)
        if not rows:
            raise ValueError(f'No {name} rules for {filename}')
        return '\n'.join(rows)

    return INCLUDE.sub(expand, template).encode(encoding)


def main():
    rules = {name: group_rules(name) for name in GROUPS}
    outputs = {
        'mihomo.yaml': render('mihomo.yaml', 'utf-8-sig', rules),
        'shadowrocket.conf': render('shadowrocket.conf', 'utf-8', rules),
    }
    for filename, contents in outputs.items():
        (DOCS / filename).write_bytes(contents)
        print(f'{filename}: {len(contents)} bytes')


if __name__ == '__main__':
    main()
