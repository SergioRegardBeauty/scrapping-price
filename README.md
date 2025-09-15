# StockX Product Price Scraper

## 1. Overview

This project contains a Python script designed to scrape product pricing information from StockX. It reads a list of products, identified by their SKU and size, from a local CSV file. For each product, it navigates to the StockX website, searches for the item, and extracts the price for the specified size.

The script then calculates several additional price points based on predefined business logic (fees, margins) and saves all the information, including the scraped and calculated prices, into a new CSV file.

To combat advanced anti-scraping measures on StockX, this script uses the `undetected-chromedriver` library, which helps the automated browser appear more like a human user.

## 2. Features

- **Automated Scraping**: Reads SKUs and sizes from a CSV and automatically scrapes StockX.
- **Dynamic Pricing**: Calculates a new price, a margined price, and a final rounded price based on the scraped data.
- **Anti-Bot Evasion**: Utilizes `undetected-chromedriver` to reduce the likelihood of being blocked.
- **Human-like Behavior**: Incorporates random delays to mimic human browsing patterns.
- **Detailed Logging**: Prints progress, status, and timing information for each item being processed.
- **Robust Error Handling**: Manages common issues like missing products or network errors gracefully.
- **Formatted Output**: Saves the final data to a new CSV file with prices formatted to two decimal places.

## 3. Prerequisites

- Python 3.8 or higher
- `pip` (Python package installer)

## 4. Setup and Installation

Follow these steps to set up the project environment:

**1. Clone the Repository (or download the files)**
If this were a Git repository, you would clone it. For now, ensure you have all the project files (`scraper.py`, `variants_a_pricer_2025-08-22.csv`, `requirements.txt`) in the same directory.

**2. Create a Python Virtual Environment**
It is highly recommended to use a virtual environment to manage project dependencies.

```bash
python3 -m venv .venv
```

**3. Activate the Virtual Environment**

- **On macOS and Linux:**
  ```bash
  source .venv/bin/activate
  ```
- **On Windows:**
  ```bash
  .venv\Scripts\activate
  ```

**4. Install Required Packages**
Install all the necessary libraries from the `requirements.txt` file.

```bash
pip install -r requirements.txt
```

## 5. Project Structure & Input

This project is organized as follows:
- `src/`: scraper code (`scraper.py`)
- `data/input/`: input CSVs (e.g. `variants_a_pricer_2025-08-22.csv`)
- `data/output/`: output CSVs (`variants_a_pricer_updated.csv`)
- `docs/`: documentation files

Place your input CSV in `data/input/`. It must contain:
- `SKU`: Stock Keeping Unit of the product
- `Taille EU`: European size of the product

## 6. How to Run the Scraper

After activating the virtual environment and ensuring the input CSV is present, run the script from your terminal:

```bash
python src/scraper.py
```

The script will open a Chrome browser window to perform the scraping. **Do not close or interact with this window**, as it is controlled by the script. You will see detailed logs printed in the terminal as it processes each item.

## 7. Output

The script generates `data/output/variants_a_pricer_updated.csv` with the original data plus the following new columns:

- `Prix StockX`: The price scraped from StockX for the given size.
- `Nouveau prix`: The StockX price plus a 6% fee and a €12.95 shipping fee.
- `Prix Marginé`: The "Nouveau prix" with a variable margin applied (based on the margin table in the script).
- `Prix arrondi`: The "Prix Marginé" rounded to the nearest multiple of 5.

All pricing columns in the output file are formatted to two decimal places.

## 8. Troubleshooting

- **`distutils` Error**: If you encounter a `ModuleNotFoundError: No module named 'distutils'`, it means a core dependency is missing. This can usually be fixed by installing `setuptools`:
  ```bash
  pip install setuptools
  ```
- **Scraping Failures**: StockX has very strong anti-bot protections. If the script fails to retrieve data, it may be because your IP address has been temporarily flagged. Running the script at a different time may help. For more consistent results, advanced solutions like residential proxy services would be required.
- **Browser Window**: The script is designed to run in a "headed" mode (with a visible browser window) as this is less likely to be detected. Ensure you have Google Chrome installed on your system.

## 9. Disclaimer

This script is intended for educational purposes. Web scraping can be against the terms of service of some websites. Please use this tool responsibly and be mindful of the website's policies. The developers of this script are not responsible for any misuse.
