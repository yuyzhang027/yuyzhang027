"""Render two self-contained SVGs from the same public calendar visitors see."""
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
import sys
from urllib.request import urlopen

COLORS = {
    # paper, ink, muted, five contribution levels, yarn, thread, highlight
    'light': ('#faf8f2', '#302720', '#756658', '#ebe6db', '#f2cda9', '#e9a06f',
              '#ce683d', '#9d4126', '#d05229', '#ffcf92', '#ffb138'),
    'dark':  ('#252420', '#fff1d8', '#c8bca8', '#3a3731', '#754631', '#ad5935',
              '#e58350', '#ffbd81', '#f58750', '#542c22', '#ffe49f'),
}


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == 'td' and 'data-date' in attr:
            day = date.fromisoformat(attr['data-date'])
            level = int(attr.get('data-level', '-1'))
            if level not in range(5):
                raise ValueError(f'Unexpected contribution level on {day}')
            self.days.append((day, level))


def parse(html):
    calendar = Calendar()
    calendar.feed(html)
    days = sorted(calendar.days)
    if not 365 <= len(days) <= 372 or days[0][0].weekday() != 6:
        raise ValueError('Incomplete GitHub calendar')
    if any((b - a).days != 1 for (a, _), (b, _) in zip(days, days[1:])):
        raise ValueError('Missing or duplicate date')
    if not 0 <= (datetime.now(timezone.utc).date() - days[-1][0]).days <= 1:
        raise ValueError('Stale GitHub calendar')
    return days


def render(days, theme):
    paper, ink, muted, *levels, yarn, thread, glow = COLORS[theme]
    active = sum(level > 0 for _, level in days)
    pitch = 954 / ((len(days) + 6) // 7)
    tiles, months = [], []
    for i, (day, level) in enumerate(days):
        week, row = divmod(i, 7)
        x = 24 + pitch * week
        if day.day == 1 and x < 950:
            months.append(f'<text x="{x:.1f}" y="258">{day:%b}</text>')
        # The ball travels 1200 units in 12 s, starting at x=-12, 2 s into the loop.
        delay = (x + 7 + 12) / 100 + row * .045 - 2
        pulse = f' style="animation-delay:{delay:.3f}s"' if level else ''
        tiles.append(f'<rect data-day="{day}" class="l{level}" x="{x:.1f}" '
                     f'y="{112 + row * 18}" width="14" height="14" rx="3"{pulse}/>')
    palette = ''.join(f'.l{i}{{--tile:{color};fill:var(--tile)}}' for i, color in enumerate(levels))
    svg = Path(__file__).with_name('calendar.svg').read_text()
    for name, value in {
        'paper': paper, 'ink': ink, 'muted': muted, 'yarn': yarn, 'thread': thread,
        'glow': glow, 'palette': palette, 'active': str(active),
        'months': '\n'.join(months), 'tiles': '\n'.join(tiles),
    }.items():
        svg = svg.replace('{{' + name + '}}', value)
    return svg


if __name__ == '__main__':
    with urlopen('https://github.com/users/yuyzhang027/contributions', timeout=25) as response:
        days = parse(response.read().decode())
    print(f'{days[0][0]} to {days[-1][0]}: {len(days)} days')
    for theme in COLORS:
        (Path(sys.argv[1]) / f'contributions-{theme}.svg').write_text(render(days, theme))
