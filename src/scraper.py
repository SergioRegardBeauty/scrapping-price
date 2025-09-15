# type: ignore
import os
import pandas as pd
import undetected_chromedriver as uc  # type: ignore
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchWindowException  # type: ignore
from bs4 import BeautifulSoup  # type: ignore
import time
import re
import math
import random
from datetime import datetime
import sys

def is_valid_sku(sku):
    """
    Check if SKU is valid (not empty and not 'N/A')
    """
    if pd.isna(sku) or sku == '' or str(sku).strip() == '':
        return False
    if str(sku).strip().upper() == 'N/A':
        return False
    return True

def get_margin(price):
    if price < 50:
        return 1.35
    elif 50 <= price < 100:
        return 1.33
    elif 100 <= price < 150:
        return 1.31
    elif 150 <= price < 200:
        return 1.29
    elif 200 <= price < 300:
        return 1.27
    elif 300 <= price < 400:
        return 1.265
    elif 400 <= price < 500:
        return 1.24
    elif 500 <= price < 750:
        return 1.22
    elif 750 <= price < 1250:
        return 1.17
    elif 1250 <= price < 2000:
        return 1.15
    else:
        return 1.11

def round_to_nearest_5(price):
    return round(price / 5) * 5

def normalize_size(size_text):
    """
    Extract numeric size from text, handling various formats like:
    - "35.5 EU" -> 35.5
    - "EU 36" -> 36.0
    - "37" -> 37.0
    - "38,5" -> 38.5
    - "EU 39 €" -> 39.0
    - "40.5€" -> 40.5
    """
    if not size_text:
        return None
    
    # Remove "EU", "€" and other non-numeric characters, keep numbers and decimal points
    normalized = re.sub(r'[^\d.,]', '', str(size_text))
    # Replace comma with dot for decimal numbers
    normalized = normalized.replace(',', '.')
    
    try:
        return float(normalized)
    except ValueError:
        return None

def sizes_match(csv_size, stockx_size):
    """
    Compare two sizes by their numeric values using math.isclose for float comparison
    """
    csv_numeric = normalize_size(csv_size)
    stockx_numeric = normalize_size(stockx_size)
    
    if csv_numeric is None or stockx_numeric is None:
        return False
    
    # Use math.isclose to handle floating point precision issues
    return math.isclose(csv_numeric, stockx_numeric, abs_tol=0.01)

def scrape_stockx(input_filename=None):
    # Function to pause if a captcha challenge appears
    def wait_for_captcha():
        # Pause iteration until captcha is resolved manually
        while True:
            url_lower = driver.current_url.lower()
            page_title = driver.title.lower()
            
            # Check for actual captcha/challenge URLs (not product names containing "challenge")
            is_captcha_url = ('/challenge' in url_lower or 
                             'captcha' in url_lower or 
                             '/security' in url_lower or
                             'cloudflare' in url_lower)
            
            # Check for captcha-related page titles
            is_captcha_title = ('just a moment' in page_title or
                               'security check' in page_title or
                               'checking your browser' in page_title or
                               'please wait' in page_title)
            
            # Only check for visible captcha elements if URL or title suggests captcha
            visible_captcha = []
            if is_captcha_url or is_captcha_title:
                try:
                    # Look for common captcha elements that are actually visible
                    captcha_selectors = [
                        '[data-testid="captcha"]',
                        '.captcha-container', 
                        '#challenge-form',
                        '.cf-challenge-form',
                        '.g-recaptcha',
                        '[data-callback*="captcha"]',
                        'iframe[src*="recaptcha"]',
                        'iframe[src*="captcha"]'
                    ]
                    
                    for selector in captcha_selectors:
                        elements = driver.find_elements(By.CSS_SELECTOR, selector)
                        for el in elements:
                            if el.is_displayed() and el.size['height'] > 0 and el.size['width'] > 0:
                                visible_captcha.append(el)
                                break
                        if visible_captcha:
                            break
                except Exception as e:
                    print(f"Error checking for captcha elements: {e}")
                    visible_captcha = []
                
            if (is_captcha_url or is_captcha_title or visible_captcha):
                print(f"🚨 Captcha detected at URL: {driver.current_url}")
                if visible_captcha:
                    print(f"   Found {len(visible_captcha)} visible captcha element(s)")
                if is_captcha_title:
                    print(f"   Page title indicates captcha: '{driver.title}'")
                input("Please solve the captcha in the browser, then press Enter to continue...")
                # after user input, refresh page source
                time.sleep(1)
                continue
            break

    # Setup Chrome driver using undetected-chromedriver
    print("Setting up driver...")
    try:
        options = uc.ChromeOptions()
        # Using headless mode is often detectable, run in normal mode first
        # options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36")
        options.add_argument("--lang=fr-FR")
        # Specify ChromeDriver main version to match installed Chrome (e.g. 139)
        driver = uc.Chrome(options=options, version_main=139)
    except Exception as e:
        print(f"Failed to setup driver: {e}")
        return
    print("Driver setup complete.")

    # Helper functions to safely navigate and reinitialize driver if window is closed
    def init_driver():
        options = uc.ChromeOptions()
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36")
        options.add_argument("--lang=fr-FR")
        return uc.Chrome(options=options, version_main=139)

    def safe_get(url):
        nonlocal driver
        try:
            driver.get(url)
        except NoSuchWindowException as e:
            print(f"Driver window closed unexpectedly, reinitializing: {e}")
            driver = init_driver()
            driver.get(url)

    # Determine file paths (fixed locations)
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    input_dir = os.path.join(base_dir, 'data', 'input')
    output_dir = os.path.join(base_dir, 'data', 'output')
    os.makedirs(output_dir, exist_ok=True)
    # Prepare logs directory
    logs_dir = os.path.join(base_dir, 'data', 'logs')
    os.makedirs(logs_dir, exist_ok=True)
    # Setup logging to both console and file
    # Logger class to tee stdout/stderr
    class Logger:
        def __init__(self, logfile_path):
            self.terminal = sys.stdout
            self.log = open(logfile_path, 'a', encoding='utf-8')
        def write(self, message):
            self.terminal.write(message)
            self.log.write(message)
            self.terminal.flush()
            self.log.flush()
        def flush(self):
            self.terminal.flush()
            self.log.flush()
    # Create logfile in logs directory
    stem = os.path.splitext(input_filename or 'variants_a_pricer_sergio.csv')[0]
    log_file_path = os.path.join(logs_dir, f"{stem}.log")
    sys.stdout = Logger(log_file_path)
    sys.stderr = sys.stdout
    print(f"Logging to file: {log_file_path}")
    # Input filename (defaults to variants_a_pricer_sergio.csv)
    filename = input_filename or 'variants_a_pricer_sergio.csv'
    input_file = os.path.join(input_dir, filename)
    # Output filename: <input_stem>_scrapped.csv
    stem = os.path.splitext(filename)[0]
    output_file = os.path.join(output_dir, f"{stem}_scrapped.csv")

    # Read the CSV file
    try:
        df = pd.read_csv(input_file)
    except FileNotFoundError:
        print(f"Error: input file not found at {input_file}")
        driver.quit()
        return
    
    # Filter out rows with empty or 'N/A' SKUs
    original_count = len(df)
    df = df[df['SKU'].apply(is_valid_sku)]
    filtered_count = len(df)
    skipped_count = original_count - filtered_count
    
    if skipped_count > 0:
        print(f"⚠️ Skipped {skipped_count} rows with empty or 'N/A' SKUs")
    print(f"📊 Processing {filtered_count} rows with valid SKUs")
    
    # Prepare JSON cache in dedicated cache folder
    cache_dir = os.path.join(base_dir, 'data', 'cache')
    os.makedirs(cache_dir, exist_ok=True)
    cache_file = os.path.join(cache_dir, f"{stem}_cache.json")
    if os.path.exists(cache_file):
        print(f"Loading cache from {cache_file}")
        import json
        try:
            with open(cache_file, 'r') as f:
                cache = json.load(f)
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Cache file is corrupted or empty, starting fresh: {e}")
            cache = {}
    else:
        cache = {}

    # Ensure columns exist, including processing duration and notes
    for col in ['Prix StockX', 'Nouveau prix', 'Prix Margine', 'Prix arrondi', 'Duree Traitement']:
        if col not in df.columns:
            df[col] = 0.0
    
    # Add Note column for tracking processing status
    if 'Note' not in df.columns:
        df['Note'] = ''

    total_start_time = datetime.now()

    # Group rows by SKU to process multiple sizes in one go, but preserve original order
    # First, add a column to track original order
    df['_original_order'] = range(len(df))
    
    # Group by SKU while preserving the order of first occurrence
    grouped_skus = df.groupby('SKU', sort=False)
    
    # Pre-filter: separate cached and uncached SKUs for efficiency
    cached_skus = []
    uncached_skus = []
    
    for sku, sku_group in grouped_skus:
        # Check if ALL sizes for this SKU are cached
        all_cached = True
        for idx, row in sku_group.iterrows():
            size_eu = str(row['Taille EU'])
            key = f"{sku}|{size_eu}"
            if key not in cache:
                all_cached = False
                break
        
        if all_cached:
            cached_skus.append((sku, sku_group))
        else:
            uncached_skus.append((sku, sku_group))
    
    # Calculate progress tracking variables for both SKUs and sizes
    total_skus = len(cached_skus) + len(uncached_skus)
    processed_skus = len(cached_skus)  # Cached SKUs are already "processed"
    
    # Calculate size counts
    total_sizes = sum(len(sku_group) for _, sku_group in cached_skus) + sum(len(sku_group) for _, sku_group in uncached_skus)
    processed_sizes = sum(len(sku_group) for _, sku_group in cached_skus)  # Cached sizes are already processed
    
    # Track processing times for estimation
    sku_processing_times = []  # Track individual SKU processing times
    
    # Apply cached data to dataframe first (fast operation)
    if cached_skus:
        cached_sizes_count = sum(len(sku_group) for _, sku_group in cached_skus)
        print(f"\n📦 Found {len(cached_skus)} fully cached SKUs ({cached_sizes_count} sizes), applying data...")
        for sku, sku_group in cached_skus:
            for idx, row in sku_group.iterrows():
                size_eu = str(row['Taille EU'])
                key = f"{sku}|{size_eu}"
                vals = cache[key]
                df.at[idx, 'Prix StockX'] = vals['Prix StockX']
                df.at[idx, 'Nouveau prix'] = vals['Nouveau prix']
                df.at[idx, 'Prix Margine'] = vals['Prix Margine']
                df.at[idx, 'Prix arrondi'] = vals['Prix arrondi']
                df.at[idx, 'Duree Traitement'] = vals.get('Durée Traitement', 0.0)
                df.at[idx, 'Note'] = vals.get('Note', '')
            print(f"  ✅ {sku} ({len(sku_group)} sizes) - loaded from cache")
    
    uncached_sizes_count = sum(len(sku_group) for _, sku_group in uncached_skus)
    print(f"\n🔄 Processing {len(uncached_skus)} SKUs ({uncached_sizes_count} sizes) that need scraping...")
    print(f"📊 Progress: {processed_skus}/{total_skus} SKUs ({processed_sizes}/{total_sizes} sizes) completed ({processed_skus/total_skus*100:.1f}%)")
    
    # Process only uncached SKUs
    sku_index = 0
    
    while sku_index < len(uncached_skus):
        sku, sku_group = uncached_skus[sku_index]
        sku_start_time = datetime.now()
        timestamp = sku_start_time.strftime('%Y-%m-%d %H:%M:%S')
        print(f"\n{timestamp} - Processing SKU: {sku} ({len(sku_group)} sizes) ===")
        
        # Check which sizes need processing (not cached) - some might be partially cached
        sizes_to_process = []
        for idx, row in sku_group.iterrows():
            size_eu = str(row['Taille EU'])
            key = f"{sku}|{size_eu}"
            
            if key in cache:
                vals = cache[key]
                df.at[idx, 'Prix StockX'] = vals['Prix StockX']
                df.at[idx, 'Nouveau prix'] = vals['Nouveau prix']
                df.at[idx, 'Prix Margine'] = vals['Prix Margine']
                df.at[idx, 'Prix arrondi'] = vals['Prix arrondi']
                df.at[idx, 'Note'] = vals.get('Note', '')
                print(f"  ✓ Size {size_eu}: cached")
            else:
                sizes_to_process.append((idx, size_eu))
        
        if not sizes_to_process:
            print(f"  All sizes for SKU {sku} are now cached, skipping...")
            sku_index += 1
            continue
            
        print(f"  Need to fetch {len(sizes_to_process)} sizes: {[size for _, size in sizes_to_process]}")
        
        # Track retry attempts for this SKU
        max_retries = 3
        retry_count = 0
        sku_success = False
        
        while retry_count < max_retries and not sku_success:
            if retry_count > 0:
                print(f"  🔄 Retry attempt {retry_count}/{max_retries} for SKU: {sku}")
                time.sleep(random.uniform(5, 10))  # Wait longer between retries
        
            # Process all uncached sizes for this SKU in one request
            try:
                # Adaptive anti-detection delay - only delay on retries or errors
                if retry_count > 0:
                    time.sleep(random.uniform(1, 3))  # Reduced delay only on retries
                else:
                    time.sleep(random.uniform(1, 2))  # Minimal delay on first attempt

                # Search for the SKU
                search_url = f"https://stockx.com/fr-fr/search?s={sku}"
                print(f"Searching for SKU at: {search_url}")
                safe_get(search_url)
                wait_for_captcha()
                # Detect no-result search page and skip caching sizes
                soup_search = BeautifulSoup(driver.page_source, 'html.parser')
                no_res = soup_search.find('p', string=lambda t: t and 'aucun résultat trouvé' in t.lower())
                if no_res:
                    print(f"No search results for SKU: {sku}")
                    for idx, size_eu in sizes_to_process:
                        print(f"  ℹ️ Size {size_eu}: no results")
                        key = f"{sku}|{size_eu}"
                        df.at[idx, 'Prix StockX'] = 0
                        df.at[idx, 'Nouveau prix'] = 0
                        df.at[idx, 'Prix Margine'] = 0
                        df.at[idx, 'Prix arrondi'] = 0
                        df.at[idx, 'Note'] = 'SKU not found'
                        cache[key] = {
                            'Prix StockX': 0,
                            'Nouveau prix': 0,
                            'Prix Margine': 0,
                            'Prix arrondi': 0,
                            'Durée Traitement': 0.0,
                            'Note': 'SKU not found',
                        }
                    sku_success = True
                    break
                
                # Wait for search results grid to be present
                try:
                    WebDriverWait(driver, 15).until(
                        lambda d: d.find_element(By.ID, "product-results") and 
                                 (d.find_element(By.CSS_SELECTOR, '[data-testid="ProductTile"]') or 
                                  d.find_element(By.XPATH, "//p[contains(text(), 'aucun résultat')]"))
                    )
                    time.sleep(1)  # Brief pause for content to settle
                except:
                    time.sleep(2)  # Fallback

                # Get page source and parse with BeautifulSoup
                soup = BeautifulSoup(driver.page_source, 'html.parser')

                # Find the first product link
                product_results = soup.find('div', {'id': 'product-results'})
                if not product_results:
                    print(f"No product results div for SKU: {sku}")
                    continue

                first_product_tile = product_results.find('div', {'data-testid': 'ProductTile'})
                if not first_product_tile:
                    print(f"No product tile found for SKU: {sku}")
                    continue
                
                product_link_element = first_product_tile.find('a')
                if not product_link_element or not product_link_element.has_attr('href'):
                    print(f"No product link found for SKU: {sku}")
                    continue

                product_url = "https://stockx.com" + product_link_element['href']
                print(f"Navigating to product page: {product_url}")

                # Go to product page
                safe_get(product_url)
                wait_for_captcha()

                # Wait for product page to fully load and initialize
                print("Waiting for product page to fully load...")
                try:
                    # Wait for either size selector or trade box to appear (whichever comes first)
                    WebDriverWait(driver, 10).until(
                        lambda d: d.find_element(By.ID, "menu-button-pdp-size-selector") or 
                                 d.find_element(By.CSS_SELECTOR, '[data-testid="trade-box-buy-amount"]')
                    )
                    time.sleep(1)  # Brief pause for JS to settle
                except:
                    time.sleep(3)  # Fallback if elements not found

                # Wait for the size selector and click with retry logic
                size_selector_available = False
                size_selector_retries = 0
                max_size_selector_retries = 3
                
                while size_selector_retries < max_size_selector_retries and not size_selector_available:
                    try:
                        if size_selector_retries > 0:
                            print(f"⚠️ Size selector retry {size_selector_retries}/{max_size_selector_retries}")
                            time.sleep(random.uniform(1, 2))  # Reduced from 2-4s to 1-2s
                        
                        size_selector_button = WebDriverWait(driver, 12).until(  # Reduced from 15s to 12s
                            EC.element_to_be_clickable((By.ID, "menu-button-pdp-size-selector"))
                        )
                        driver.execute_script("arguments[0].click();", size_selector_button)

                        # Wait for the size list to become visible
                        try:
                            WebDriverWait(driver, 8).until(  # Reduced from 10s to 8s
                                EC.visibility_of_element_located((By.ID, "menu-list-pdp-size-selector"))
                            ) 
                            time.sleep(random.uniform(0.5, 1))  # Reduced from 1-2s to 0.5-1s
                            size_selector_available = True
                            print("✅ Size selector opened successfully")
                        except Exception as e:
                            print(f"Size list did not become visible: {e}")
                            size_selector_retries += 1
                            
                    except Exception as e:
                        print(f"Size selector not found or not clickable: {e}")
                        size_selector_retries += 1

                # Only fall back to direct price if we have one size OR all retries failed
                if not size_selector_available:
                    if len(sizes_to_process) > 1:
                        print(f"❌ Size selector failed after {max_size_selector_retries} attempts for multi-size product")
                        print("This product has multiple sizes but size selector is not working - retrying entire page")
                        retry_count += 1
                        continue
                    else:
                        print("Single size product - proceeding with direct price extraction")

                if size_selector_available:
                    # Process using size selector (original logic)
            
                    # Ensure we're on the EU size tab before extracting sizes
                    try:
                        print("Checking for EU size conversion tab...")
                        eu_tab_buttons = driver.find_elements(By.CSS_SELECTOR, '[data-testid="size-conversion-chip"]')
                        for tab_button in eu_tab_buttons:
                            if tab_button.text.strip() == "EU":
                                # Check if it's already selected (has the active class)
                                if "css-1huu3vb" not in tab_button.get_attribute("class"):
                                    print("Switching to EU size tab...")
                                    driver.execute_script("arguments[0].click();", tab_button)
                                    time.sleep(0.5)  # Reduced wait for tab switch
                                else:
                                    print("Already on EU tab")
                                break
                        else:
                            print("EU tab not found, proceeding with current tab")
                    except Exception as e:
                        print(f"Could not switch to EU tab: {e}")
                        # Continue anyway - maybe the product doesn't have size conversion tabs

                    # Get page source again after potential tab switch
                    soup = BeautifulSoup(driver.page_source, 'html.parser')
                    
                    # Find the size
                    sizes_container = soup.find('div', {'id': 'menu-list-pdp-size-selector'})
                    if sizes_container:
                        # Look for both regular size buttons and the "Tout" (All/One Size) button
                        size_buttons = sizes_container.find_all('button', {'data-testid': 'size-selector-button'})
                        
                        # Also look for the "Tout" button (One Size products)
                        tout_buttons = sizes_container.find_all('button', {'role': 'menuitemradio'})
                        for tout_button in tout_buttons:
                            label_span = tout_button.find('span', {'data-testid': 'selector-label'})
                            if label_span and label_span.text.strip().lower() in ['tout', 'all']:
                                size_buttons.append(tout_button)
                        
                        print(f"Found {len(size_buttons)} size buttons.")

                        # Extract all available sizes with prices and track all sizes (even without prices)
                        available_sizes = {}
                        all_available_sizes = []  # Track all sizes that exist on the page
                        
                        for button in size_buttons:
                            size_label_element = button.find('span', {'data-testid': 'selector-label'})
                            if size_label_element:
                                button_size_text = size_label_element.text.strip()
                                all_available_sizes.append(button_size_text)  # Track that this size exists
                                print(f"    • Available size button: {button_size_text}")
                                
                                # Extract price for this size
                                price_element = button.find('span', {'data-testid': 'selector-secondary-label'})
                                if price_element:
                                    price_text = price_element.text.strip()
                                    
                                    # Handle different price formats
                                    if 'OFFRE' in price_text.upper() or 'BID' in price_text.upper():
                                        print(f"      ❌ Size {button_size_text} shows BID/OFFRE - no fixed price")
                                        continue
                                    elif '€' in price_text:
                                        clean_price_text = price_text.replace('€', '').replace('\u00a0', '').replace(' ', '').strip()
                                        try:
                                            price = float(re.sub(r'[^\d,.]', '', clean_price_text).replace(',', '.'))
                                            available_sizes[button_size_text] = price
                                            print(f"      ✓ Size {button_size_text}: {price}€")
                                        except ValueError:
                                            print(f"      ❌ Could not parse price '{price_text}' for size {button_size_text}")
                        
                        # Now match our needed sizes with available sizes
                        for idx, size_eu in sizes_to_process:
                            matched = False
                            
                            # Special handling for One Size products
                            if str(size_eu).upper() in ['OS', 'ONE SIZE', 'ONESIZE']:
                                # Look for "Tout" (All) button which represents One Size
                                for stockx_size, price in available_sizes.items():
                                    if stockx_size.lower() in ['tout', 'all']:
                                        print(f"  ✅ Matched OS with {stockx_size}: {price}€")
                                        
                                        # Store in dataframe
                                        df.at[idx, 'Prix StockX'] = price
                                        
                                        # Calculations
                                        nouveau_prix = (price * 1.06) + 12.95
                                        df.at[idx, 'Nouveau prix'] = nouveau_prix
                                        
                                        margin = get_margin(nouveau_prix)
                                        prix_margine = nouveau_prix * margin
                                        df.at[idx, 'Prix Margine'] = prix_margine
                                        
                                        prix_arrondi = round_to_nearest_5(prix_margine)
                                        df.at[idx, 'Prix arrondi'] = prix_arrondi
                                        
                                        print(f"    Calculated: Nouveau={nouveau_prix:.2f}, Margine={prix_margine:.2f}, Arrondi={prix_arrondi}")
                                        
                                        # Store in cache
                                        key = f"{sku}|{size_eu}"
                                        df.at[idx, 'Note'] = 'Price found (One Size)'
                                        cache[key] = {
                                            'Prix StockX': price,
                                            'Nouveau prix': nouveau_prix,
                                            'Prix Margine': prix_margine,
                                            'Prix arrondi': prix_arrondi,
                                            'Durée Traitement': 0.0,  # Will be updated later
                                            'Product URL': product_url,
                                            'Note': 'Price found (One Size)',
                                        }
                                        matched = True
                                        break
                            else:
                                # Regular size matching for numbered sizes
                                for stockx_size, price in available_sizes.items():
                                    if sizes_match(size_eu, stockx_size):
                                        print(f"  ✅ Matched size {size_eu} with {stockx_size}: {price}€")
                                        
                                        # Store in dataframe
                                        df.at[idx, 'Prix StockX'] = price
                                        
                                        # Calculations
                                        nouveau_prix = (price * 1.06) + 12.95
                                        df.at[idx, 'Nouveau prix'] = nouveau_prix
                                        
                                        margin = get_margin(nouveau_prix)
                                        prix_margine = nouveau_prix * margin
                                        df.at[idx, 'Prix Margine'] = prix_margine
                                        
                                        prix_arrondi = round_to_nearest_5(prix_margine)
                                        df.at[idx, 'Prix arrondi'] = prix_arrondi
                                        
                                        print(f"    Calculated: Nouveau={nouveau_prix:.2f}, Margine={prix_margine:.2f}, Arrondi={prix_arrondi}")
                                        
                                        # Store in cache
                                        key = f"{sku}|{size_eu}"
                                        df.at[idx, 'Note'] = 'Price found (Size specific)'
                                        cache[key] = {
                                            'Prix StockX': price,
                                            'Nouveau prix': nouveau_prix,
                                            'Prix Margine': prix_margine,
                                            'Prix arrondi': prix_arrondi,
                                            'Durée Traitement': 0.0,  # Will be updated later
                                            'Product URL': product_url,
                                            'Note': 'Price found (Size specific)',
                                        }
                                        matched = True
                                        break
                            
                            if not matched:
                                # Check if the requested size exists on the page (but maybe without price)
                                size_exists_on_page = False
                                
                                # Check for One Size products
                                if str(size_eu).upper() in ['OS', 'ONE SIZE', 'ONESIZE']:
                                    for stockx_size in all_available_sizes:
                                        if stockx_size.lower() in ['tout', 'all']:
                                            size_exists_on_page = True
                                            break
                                else:
                                    # Check for regular numbered sizes
                                    for stockx_size in all_available_sizes:
                                        if sizes_match(size_eu, stockx_size):
                                            size_exists_on_page = True
                                            break
                                
                                key = f"{sku}|{size_eu}"
                                if size_exists_on_page:
                                    print(f"  ℹ️ Size {size_eu} exists but no price available")
                                    note = 'No price available'
                                else:
                                    print(f"  ❌ Size {size_eu} not found on product page")
                                    note = 'Size not found'
                                
                                # Cache with appropriate note
                                df.at[idx, 'Note'] = note
                                cache[key] = {
                                    'Prix StockX': 0,
                                    'Nouveau prix': 0,
                                    'Prix Margine': 0,
                                    'Prix arrondi': 0,
                                    'Durée Traitement': 0.0,
                                    'Product URL': product_url,
                                    'Note': note,
                                }
                        
                        # If we reach here successfully, mark as successful
                        sku_success = True
                        print(f"  ✅ Successfully processed SKU: {sku}")
                        
                    else:
                        print(f"No sizes container found for SKU: {sku}")
                        # This might be a retry-able error
                        retry_count += 1
                        continue
                    
                        
                else:
                    # Fallback: No size selector available, extract price directly from product page
                    print("Extracting price directly from product page (no size selector)...")
                    
                    try:
                        # Look for the buy now price element
                        buy_price_element = driver.find_element(By.CSS_SELECTOR, '[data-testid="trade-box-buy-amount"]')
                        price_text = buy_price_element.text.strip()
                        
                        print(f"Found buy price element: {price_text}")
                        
                        # Extract price from text like "266 €" or "266€"
                        if '€' in price_text:
                            clean_price_text = price_text.replace('€', '').replace('\u00a0', '').replace(' ', '').strip()
                            try:
                                price = float(re.sub(r'[^\d,.]', '', clean_price_text).replace(',', '.'))
                                print(f"Extracted price: {price}€")
                                
                                # Process all sizes for this SKU with the same price
                                for idx, size_eu in sizes_to_process:
                                    print(f"  ✅ Processing size {size_eu} with direct price: {price}€")
                                    
                                    # Store in dataframe
                                    df.at[idx, 'Prix StockX'] = price
                                    
                                    # Calculations
                                    nouveau_prix = (price * 1.06) + 12.95
                                    df.at[idx, 'Nouveau prix'] = nouveau_prix
                                    
                                    margin = get_margin(nouveau_prix)
                                    prix_margine = nouveau_prix * margin
                                    df.at[idx, 'Prix Margine'] = prix_margine
                                    
                                    prix_arrondi = round_to_nearest_5(prix_margine)
                                    df.at[idx, 'Prix arrondi'] = prix_arrondi
                                    
                                    print(f"    Calculated: Nouveau={nouveau_prix:.2f}, Margine={prix_margine:.2f}, Arrondi={prix_arrondi}")
                                    
                                    # Store in cache
                                    key = f"{sku}|{size_eu}"
                                    cache[key] = {
                                        'Prix StockX': price,
                                        'Nouveau prix': nouveau_prix,
                                        'Prix Margine': prix_margine,
                                        'Prix arrondi': prix_arrondi,
                                        'Durée Traitement': 0.0,  # Will be updated later
                                    }
                                
                                sku_success = True
                                print(f"  ✅ Successfully processed SKU: {sku} (direct price method)")
                                
                            except ValueError as e:
                                print(f"Could not parse price '{price_text}': {e}")
                                retry_count += 1
                                continue
                        else:
                            print(f"No € symbol found in price text: {price_text}")
                            retry_count += 1
                            continue
                            
                    except Exception as e:
                        print(f"Could not find buy price element: {e}")
                        print("Trying alternative price selectors...")
                        
                        # Try alternative selectors for price
                        try:
                            # Look for last sale price as fallback
                            last_sale_elements = driver.find_elements(By.CSS_SELECTOR, '[data-component="LastSale"] .css-1i8z030')
                            if last_sale_elements:
                                price_text = last_sale_elements[0].text.strip()
                                print(f"Found last sale price: {price_text}")
                                
                                if '€' in price_text:
                                    clean_price_text = price_text.replace('€', '').replace('\u00a0', '').replace(' ', '').strip()
                                    try:
                                        price = float(re.sub(r'[^\d,.]', '', clean_price_text).replace(',', '.'))
                                        print(f"Using last sale price: {price}€")
                                        
                                        # Process all sizes with this price (same logic as above)
                                        for idx, size_eu in sizes_to_process:
                                            key = f"{sku}|{size_eu}"
                                            cache[key] = {
                                                'Prix StockX': price,
                                                'Nouveau prix': (price * 1.06) + 12.95,
                                                'Prix Margine': ((price * 1.06) + 12.95) * get_margin((price * 1.06) + 12.95),
                                                'Prix arrondi': round_to_nearest_5(((price * 1.06) + 12.95) * get_margin((price * 1.06) + 12.95)),
                                                'Durée Traitement': 0.0,
                                                'Product URL': product_url,
                                                'Note': 'Price found (Last sale)',
                                            }
                                            df.at[idx, 'Prix StockX'] = price
                                            df.at[idx, 'Nouveau prix'] = cache[key]['Nouveau prix']
                                            df.at[idx, 'Prix Margine'] = cache[key]['Prix Margine']
                                            df.at[idx, 'Prix arrondi'] = cache[key]['Prix arrondi']
                                            df.at[idx, 'Note'] = 'Price found (Last sale)'
                                        
                                        sku_success = True
                                        print(f"  ✅ Successfully processed SKU: {sku} (last sale price method)")
                                        
                                    except ValueError as e:
                                        print(f"Could not parse last sale price '{price_text}': {e}")
                                        retry_count += 1
                                        continue
                                else:
                                    print(f"No € symbol in last sale price: {price_text}")
                                    retry_count += 1
                                    continue
                            else:
                                print("No alternative price elements found")
                                retry_count += 1
                                continue
                                
                        except Exception as e2:
                            print(f"Alternative price extraction also failed: {e2}")
                            retry_count += 1
                            continue

            except NoSuchWindowException as e:
                # Browser window closed unexpectedly; stop processing
                print(f"NoSuchWindowException encountered: {e} — quitting scraper.")
                driver.quit()
                return
            except Exception as e:
                # Log full exception with traceback
                import traceback
                err_msg = repr(e)
                print(f"  ❌ Error occurred for SKU {sku} (attempt {retry_count + 1}/{max_retries}): {err_msg}")
                if retry_count < max_retries - 1:
                    print("Full traceback below:")
                    print(traceback.format_exc())
                retry_count += 1
                continue
        
        # After retry loop - check if we succeeded or exhausted retries
        if not sku_success:
            print(f"  ❌ Failed to process SKU {sku} after {max_retries} attempts. Moving to next SKU.")
        
        # Calculate processing duration for this SKU
        sku_end_time = datetime.now()
        duration = (sku_end_time - sku_start_time).total_seconds()
        timestamp = sku_end_time.strftime('%Y-%m-%d %H:%M:%S')
        print(f"  {timestamp} - Duration for SKU {sku}: {duration:.2f}s")
        
        # Update duration for all processed sizes (only if successful)
        if sku_success:
            for idx, size_eu in sizes_to_process:
                key = f"{sku}|{size_eu}"
                if key in cache:
                    cache[key]['Durée Traitement'] = duration
                    df.at[idx, 'Duree Traitement'] = duration
            processed_skus += 1  # Increment only on success
            processed_sizes += len(sizes_to_process)  # Add the sizes we just processed
            
            # Track processing time for estimation
            sku_processing_times.append(duration)
        
        # Calculate time estimation
        elapsed_time = (datetime.now() - total_start_time).total_seconds()
        avg_time_per_sku = elapsed_time / max(1, processed_skus) if processed_skus > 0 else 0
        remaining_skus = total_skus - processed_skus
        estimated_remaining_time = avg_time_per_sku * remaining_skus
        
        # Format time estimation
        if estimated_remaining_time > 3600:  # More than 1 hour
            eta_str = f"{estimated_remaining_time/3600:.1f}h"
        elif estimated_remaining_time > 60:  # More than 1 minute
            eta_str = f"{estimated_remaining_time/60:.1f}m"
        else:
            eta_str = f"{estimated_remaining_time:.0f}s"
        
        # Show enhanced progress after each SKU (success or failure)
        progress_pct = (processed_skus / total_skus) * 100
        size_progress_pct = (processed_sizes / total_sizes) * 100
        remaining_uncached = len(uncached_skus) - sku_index - 1
        remaining_sizes = total_sizes - processed_sizes
        
        print(f"📊 Progress: {processed_skus}/{total_skus} SKUs ({progress_pct:.1f}%) | {processed_sizes}/{total_sizes} sizes ({size_progress_pct:.1f}%)")
        print(f"⏰ Remaining: {remaining_uncached} SKUs, {remaining_sizes} sizes | ETA: {eta_str}")
        if len(sku_processing_times) >= 3:  # Show average after processing a few SKUs
            recent_avg = sum(sku_processing_times[-3:]) / 3  # Average of last 3 SKUs
            print(f"📈 Avg time per SKU: {recent_avg:.1f}s (recent) | {avg_time_per_sku:.1f}s (overall)")
        
        # Save cache after each SKU
        with open(cache_file, 'w') as f:
            import json
            json.dump(cache, f)
        
        # Move to next SKU
        sku_index += 1

    driver.quit()
    
    total_end_time = datetime.now()
    print(f"Total scraping time: {total_end_time - total_start_time}")

    # Remove the temporary order column before saving
    if '_original_order' in df.columns:
        df = df.drop('_original_order', axis=1)

    # Save the updated dataframe
    df.to_csv(output_file, index=False, float_format='%.2f')
    print(f"Scraping finished. Data saved to {output_file}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="StockX scraper for product prices")
    parser.add_argument("-f", "--file", help="Input CSV filename in data/input/", default=None)
    args = parser.parse_args()
    scrape_stockx(input_filename=args.file)