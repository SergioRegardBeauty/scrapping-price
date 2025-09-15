#!/usr/bin/env python3
"""
Cache summary script for StockX scraper.
Counts SKUs in the JSON cache where 'Nouveau prix' is different from 0.0.
"""
import argparse
import json
import sys


def parse_args():
    parser = argparse.ArgumentParser(
        description='Summarize cache entries for StockX scraper.'
    )
    parser.add_argument(
        '-c', '--cachefile',
        default='data/cache/products_list_cache.json',
        help="Path to the JSON cache file"
    )
    return parser.parse_args()


def main():
    args = parse_args()
    try:
        with open(args.cachefile, 'r') as f:
            cache = json.load(f)
    except FileNotFoundError:
        print(f"Cache file not found: {args.cachefile}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Invalid JSON in cache file: {e}", file=sys.stderr)
        sys.exit(1)

    # Collect SKUs where 'Nouveau prix' != 0.0
    valid_skus = [sku for sku, info in cache.items() if info.get('Nouveau prix', 0.0) != 0.0]
    count = len(valid_skus)

    print(f"Total SKUs with 'Nouveau prix' != 0.0: {count}")
    if valid_skus:
        print("SKUs:")
        for sku in sorted(valid_skus):
            print(f"  {sku}")


if __name__ == '__main__':
    main()
