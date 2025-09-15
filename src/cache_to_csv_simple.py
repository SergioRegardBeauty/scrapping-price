#!/usr/bin/env python3
"""
Simple script to convert cache to CSV using current project structure.
Run from project root: python src/cache_to_csv_simple.py [cache_name]
"""

import json
import pandas as pd
import os
import sys
from pathlib import Path

def convert_cache_to_csv(cache_name=None):
    """Convert a cache file to CSV format"""
    
    # Setup paths
    base_dir = Path(__file__).parent.parent
    cache_dir = base_dir / 'data' / 'cache'
    input_dir = base_dir / 'data' / 'input'
    output_dir = base_dir / 'data' / 'output'
    
    # If no cache name provided, list available cache files
    if cache_name is None:
        cache_files = list(cache_dir.glob('*_cache.json'))
        if not cache_files:
            print("No cache files found in data/cache/")
            return
        
        print("Available cache files:")
        for i, cache_file in enumerate(cache_files, 1):
            stem = cache_file.stem.replace('_cache', '')
            print(f"  {i}. {cache_file.name} -> {stem}")
        
        choice = input(f"\nSelect cache file (1-{len(cache_files)}) or enter name: ").strip()
        
        try:
            cache_file = cache_files[int(choice) - 1]
            cache_name = cache_file.stem.replace('_cache', '')
        except (ValueError, IndexError):
            cache_name = choice
    
    # Setup file paths
    cache_file = cache_dir / f"{cache_name}_cache.json"
    input_file = input_dir / f"{cache_name}.csv"
    output_file = output_dir / f"{cache_name}_from_cache.csv"
    
    print(f"Converting: {cache_file.name} -> {output_file.name}")
    
    # Load cache
    try:
        with open(cache_file, 'r') as f:
            cache = json.load(f)
        print(f"✓ Loaded cache with {len(cache)} entries")
    except FileNotFoundError:
        print(f"✗ Cache file not found: {cache_file}")
        return
    except json.JSONDecodeError as e:
        print(f"✗ Invalid JSON: {e}")
        return
    
    # Load input CSV
    try:
        df = pd.read_csv(input_file)
        print(f"✓ Loaded input CSV with {len(df)} rows")
    except FileNotFoundError:
        print(f"✗ Input CSV not found: {input_file}")
        return
    
    # Add output columns if they don't exist (but don't fill with default values)
    output_columns = ['Prix StockX', 'Nouveau prix', 'Prix Margine', 'Prix arrondi']
    for col in output_columns:
        if col not in df.columns:
            df[col] = None  # Use None so unprocessed items remain empty
    
    # Statistics
    stats = {'total': len(df), 'found': 0, 'with_prices': 0}
    
    # Merge cache data
    for index, row in df.iterrows():
        sku = row['SKU']
        size_eu = str(row['Taille EU'])
        key = f"{sku}|{size_eu}"
        
        if key in cache:
            stats['found'] += 1
            cached = cache[key]
            
            # Check if we have actual prices (handle NaN properly)
            prix_stockx = cached.get('Prix StockX', 0)
            # Convert NaN to 0 for comparison
            if pd.isna(prix_stockx):
                prix_stockx = 0
            
            if prix_stockx > 0:
                stats['with_prices'] += 1
            
            # Update with cached values, ensuring NaN becomes 0.0 for processed items
            for col in output_columns:
                value = cached.get(col, 0)
                # Replace any NaN with 0.0 (this means it was processed but no price found)
                if pd.isna(value):
                    value = 0.0
                df.at[index, col] = value
        # Note: Items not in cache remain unchanged (empty) - they haven't been processed yet
    
    # Create output directory
    output_dir.mkdir(exist_ok=True)
    
    # Save CSV
    df.to_csv(output_file, index=False, float_format='%.2f')
    
    # Results
    print(f"✓ Saved to: {output_file}")
    print(f"✓ Found {stats['found']}/{stats['total']} items in cache")
    print(f"✓ {stats['with_prices']} items have prices")
    
    if stats['with_prices'] > 0:
        success_rate = (stats['with_prices'] / stats['total']) * 100
        print(f"✓ Success rate: {success_rate:.1f}%")

if __name__ == "__main__":
    cache_name = sys.argv[1] if len(sys.argv) > 1 else None
    convert_cache_to_csv(cache_name)
