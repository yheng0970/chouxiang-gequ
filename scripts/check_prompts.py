"""Read-only check of two independent music prompts sharing a lyric sheet. Python 3.8+."""
import argparse
import json
from pathlib import Path


def size(text, unit):
    if unit == 'utf8':
        return len(text.encode('utf-8'))
    if unit == 'utf16':
        return len(text.encode('utf-16-le')) // 2
    return len(text)


def check(lyrics, a, b, hooks=(), limit=None, unit='chars'):
    fields = {'lyrics': lyrics, 'A': a, 'B': b}
    errors = [key + ': empty' for key, text in fields.items() if not text.strip()]
    if a.strip() == b.strip():
        errors.append('A and B are identical')
    counts = {k: size(t, unit) for k, t in fields.items()}
    matches = {}
    for h in hooks:
        if not h.strip():
            errors.append('empty hook')
            continue
        matches[h] = {k: t.count(h) for k, t in fields.items()}
        missing = [k for k, n in matches[h].items() if not n]
        if missing:
            errors.append('missing exact hook in ' + ','.join(missing) + ': ' + h)
    result = {'unit': unit, 'length': counts, 'exact_hook_counts': matches, 'errors': errors}
    if limit is not None:
        result['description_limit'] = limit
        result['excess'] = {k: max(0, counts[k] - limit) for k in ('A', 'B')}
        result['fits_by_size_only'] = [k for k in ('A', 'B') if counts[k] <= limit]
    return result


def main():
    cli = argparse.ArgumentParser(description='Count actual UTF-8 file contents, including punctuation, spaces and newlines. Limit applies to each description field, not lyrics.')
    for k in ('lyrics', 'A', 'B'):
        cli.add_argument(k, type=Path)
    cli.add_argument('--unit', choices=['chars', 'utf8', 'utf16'], default='chars')
    cli.add_argument('--limit', type=int)
    cli.add_argument('--hook', action='append', default=[], help='Exact substring required in lyrics and both prompts; repeatable.')
    args = cli.parse_args()
    if args.limit is not None and args.limit < 0:
        cli.error('limit must be non-negative')
    try:
        lyrics, a, b = [p.read_bytes().decode('utf-8-sig') for p in (args.lyrics, args.A, args.B)]
    except (OSError, UnicodeError) as exc:
        cli.error(str(exc))
    report = check(lyrics, a, b, args.hook, args.limit, args.unit)
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 1 if report['errors'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
