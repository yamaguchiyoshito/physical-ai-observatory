"""Prepare a completed JST calendar period; no remote fetching or publishing."""
from __future__ import annotations
import argparse
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from observatory.production import prepare
from observatory.store import CORE


def period_dates(period: str, today: date):
    end = today - timedelta(days=1)
    if period == 'daily':
        start = end
    elif period == 'weekly':
        start = end - timedelta(days=6)
    elif period == 'monthly':
        end = today.replace(day=1) - timedelta(days=1)
        start = end.replace(day=1)
    else:
        raise ValueError('explicit dates required for this pipeline')
    return start.isoformat(), end.isoformat(), today.isoformat()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--period', choices=['daily','weekly','monthly'], required=True)
    p.add_argument('--today', type=date.fromisoformat)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    dates = period_dates(a.period, a.today or datetime.now(ZoneInfo('Asia/Tokyo')).date())
    m, w = prepare(CORE, 'core', a.period, *dates, a.out)
    print(m['run_id'], *dates, *w)

if __name__ == '__main__':
    main()
