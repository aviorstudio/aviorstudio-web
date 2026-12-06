"""Verify the product-owned static output contract."""
from pathlib import Path

dist = Path('dist')
revik = dist / 'fieldsofrevik'
for name in ('index', 'tools/index', 'devtools/index', 'games/index', 'fieldsofrevik/index'):
    page = dist / (name + '.html')
    if not page.is_file() or not page.stat().st_size:
        raise SystemExit(f'{page} is missing or empty')
if 'id="fieldsofrevik"' not in (dist / 'games/index.html').read_text(encoding='utf-8'):
    raise SystemExit('Games must include the Fields of Revik card')
javascript = sorted(path for path in dist.rglob('*.js') if revik not in path.parents)
if javascript:
    raise SystemExit('Unexpected JavaScript outside Fields of Revik: ' + ', '.join(map(str, javascript)))
print('Studio pages and Fields of Revik verified')
