#!/usr/bin/env python3
"""
Log summary script for StockX scraper.
Counts unique SKUs processed, errored, and successfully completed for a given day.
"""
import argparse
import datetime
import re
import sys

def parse_args():
    today = datetime.datetime.now().strftime('%Y-%m-%d')
    parser = argparse.ArgumentParser(
        description='Summarize StockX scraper logs for a specific date.'
    )
    parser.add_argument(
        '-d', '--date',
        default=today,
        help='Date to filter logs (format YYYY-MM-DD). Defaults to today.'
    )
    parser.add_argument(
        '-l', '--logfile',
        default='data/logs/products_list.log',
        help='Path to the log file.'
    )
    return parser.parse_args()


def main():
    args = parse_args()
    date_prefix = args.date
    
    # Load all lines
    with open(args.logfile, 'r') as f:
        lines = f.readlines()

    # Determine if log uses date prefixes
    use_date = any(line.startswith(date_prefix) for line in lines)

    # Compile regex patterns based on whether dates are present
    if use_date:
        pattern_proc = re.compile(rf'^{date_prefix}.*Processing SKU: (\S+)')
        pattern_err = re.compile(rf'^{date_prefix}.*An error occurred for SKU (\S+):')
    else:
        pattern_proc = re.compile(r'Processing SKU: (\S+)')
        pattern_err = re.compile(r'An error occurred for SKU (\S+):')

    processed = set()
    errors = set()

    for line in lines:
        line = line.rstrip('\n')
        if use_date and not line.startswith(date_prefix) and line not in lines:
            # skip lines not for the given date if dates are present
            continue
        m = pattern_proc.search(line)
        if m:
            processed.add(m.group(1))
            continue
        m2 = pattern_err.search(line)
        if m2:
            errors.add(m2.group(1))

    success = processed - errors

    print(f"Date: {date_prefix}")
    print(f"Total unique SKUs processed: {len(processed)}")
    print(f"Total unique SKUs errored:   {len(errors)}")
    print(f"Total successful SKUs:     {len(success)}")

    if errors:
        print("\nErrored SKUs:")
        for sku in sorted(errors):
            print(f"  {sku}")

if __name__ == '__main__':
    main()
