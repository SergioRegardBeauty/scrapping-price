#!/usr/bin/env python3
"""
Script to clean cache entries where all price values are 0.0.
These entries will be removed so that they are reprocessed in the scraper.
"""

import argparse
import json
import os
import sys


def parse_args():
    parser = argparse.ArgumentParser(
        description="Clean cache file entries with all price fields equal to 0.0."
    )
    parser.add_argument(
        '-c', '--cachefile',
        default='data/cache/products_list_cache.json',
        help="Path to the JSON cache file (default: data/cache/products_list_cache.json)"
    )
    return parser.parse_args()


def main():
    args = parse_args()
    cachefile = args.cachefile

    if not os.path.exists(cachefile):
        print(f"Cache file {cachefile} does not exist.", file=sys.stderr)
        sys.exit(1)

    try:
        with open(cachefile, 'r') as f:
            cache = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error parsing cache file: {e}", file=sys.stderr)
        sys.exit(1)

    keys_to_check = ["Prix StockX", "Nouveau prix", "Prix Margine", "Prix arrondi"]
    initial_count = len(cache)
    cleaned_cache = {}
    removed_count = 0

    for key, data in cache.items():
        # Remove items where all price fields equal 0.0
        if all(data.get(k, 0.0) == 0.0 for k in keys_to_check):
            removed_count += 1
        else:
            cleaned_cache[key] = data

    with open(cachefile, 'w') as f:
        json.dump(cleaned_cache, f, indent=4)

    print(f"Removed {removed_count} empty cache entries from {cachefile}.")
    print(f"Remaining cache items: {len(cleaned_cache)}.")


if __name__ == "__main__":
    main()
