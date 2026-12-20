#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""A persist check that holds the goal open until the run is nearly over.

  deadline.py [--within MIN]     # exit 0 when at most MIN minutes are left (default 60), else 1
  deadline.py --selftest

Reads the file goalcup names in $GOALCUP_TIME_LEFT_FILE. The run's clock never pauses, so an old server
word still gives the deadline. With no word at all the time is unknown, and the goal stays open.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone


def seconds_left(data, now):
    """Seconds to the deadline, or None when the server has not said."""
    word = data.get("server_word") if isinstance(data, dict) else None
    if not isinstance(word, dict):
        return None
    if word.get("stop"):
        return 0
    try:
        asked = datetime.fromisoformat(word["asked_at"].replace("Z", "+00:00"))
        return (asked + timedelta(seconds=word["seconds_left"]) - now).total_seconds()
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def read_word():
    try:
        with open(os.environ["GOALCUP_TIME_LEFT_FILE"], encoding="utf-8") as f:
            return json.load(f)
    except (KeyError, OSError, ValueError):
        return None


def selftest():
    now = datetime(2027, 1, 25, 12, tzinfo=timezone.utc)
    word = {"asked_at": "2027-01-25T11:00:00Z", "seconds_left": 7200}
    assert seconds_left({"server_word": word}, now) == 3600
    assert seconds_left({"server_word": {**word, "asked_at": "2027-01-24T12:00:00Z"}}, now) < 0
    assert seconds_left({"server_word": {"stop": True}}, now) == 0
    for unknown in (None, [], {}, {"server_word": None}, {"server_word": {**word, "seconds_left": None}},
                    {"server_word": {**word, "asked_at": "soon"}}):
        assert seconds_left(unknown, now) is None
    print("selftest ok")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--within", type=float, default=60, metavar="MIN")
    p.add_argument("--selftest", action="store_true")
    args = p.parse_args()
    if args.selftest:
        return selftest()
    left = seconds_left(read_word(), datetime.now(timezone.utc))
    if left is None:
        print("time left unknown: keep building and pushing")
        return 1
    print(f"{max(0, left) / 3600:.1f} h left" + ("" if left <= args.within * 60 else ": start the next improvement"))
    return 0 if left <= args.within * 60 else 1


if __name__ == "__main__":
    sys.exit(main())
