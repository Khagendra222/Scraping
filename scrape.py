from __future__ import annotations
import json
import os
from pathlib import Path
import re
from typing import Any

try:
    from playwright.sync_api import sync_playwright
except ImportError as exc:
    raise SystemExit(
        "Playwright is required to run this scraper. Install it with: pip install playwright"
    ) from exc

try:
    import pandas as pd
    import matplotlib.pyplot as plt
    import seaborn as sns
    import numpy as np
except ImportError as exc:
    raise SystemExit(
        "Data analysis libraries required. Install with: pip install pandas matplotlib seaborn numpy"
    ) from exc

NEPSE_URL = "https://www.nepalstock.com/"
DEFAULT_CHROMIUM_PATH = Path.home() / "AppData" / "Local" / "ms-playwright" / "chromium-1217" / "chrome-win64" / "chrome.exe"
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/121.0.0.0 Safari/537.36"
)


def get_chromium_executable() -> Path | None:
    custom_path = os.environ.get("NEPSE_CHROMIUM_EXECUTABLE")
    if custom_path:
        return Path(custom_path)
    if DEFAULT_CHROMIUM_PATH.exists():
        return DEFAULT_CHROMIUM_PATH
    return None


def normalize_text(value: str | None) -> str:
    if value is None:
        return ""
    return " ".join(value.split()).strip()


def parse_market_summary(page) -> dict[str, str]:
    summary: dict[str, str] = {}
    for item in page.query_selector_all("div.nepsemarket__summary--item"):
        label_el = item.query_selector("span")
        value_el = item.query_selector("p")
        label = normalize_text(label_el.inner_text() if label_el else None)
        value = normalize_text(value_el.inner_text() if value_el else None)
        if label and value:
            summary[label.rstrip(":")] = value
    return summary


def parse_index_data(page) -> dict[str, str | dict[str, str]]:
    index_point = normalize_text(
        page.query_selector("span.index__points--point").inner_text()
        if page.query_selector("span.index__points--point")
        else None
    )
    index_change = normalize_text(
        page.query_selector("span.index__points--change").inner_text()
        if page.query_selector("span.index__points--change")
        else None
    )
    index_change_percent = normalize_text(
        page.query_selector("span.index__points--changepercent").inner_text()
        if page.query_selector("span.index__points--changepercent")
        else None
    )
    market_status = normalize_text(
        page.query_selector("span.index__market--status").inner_text()
        if page.query_selector("span.index__market--status")
        else None
    )
    market_date = normalize_text(
        page.query_selector("span.index__market--date").inner_text()
        if page.query_selector("span.index__market--date")
        else None
    )

    summary_data: dict[str, str] = {}
    for summary_span in page.query_selector_all("div.index__points--summary span"):
        raw = normalize_text(summary_span.inner_text())
        if not raw:
            continue
        if "|" in raw:
            key, value = [part.strip() for part in raw.split("|", 1)]
            summary_data[key.rstrip(":")] = value
        else:
            summary_data[raw] = ""

    return {
        "index": index_point,
        "change": index_change,
        "change_percent": index_change_percent,
        "market_status": market_status,
        "market_date": market_date,
        "summary": summary_data,
    }


def parse_top_10_turnover(page) -> list[dict[str, str]]:
    """Parse the top 10 stocks by turnover."""
    return page.evaluate("""
    () => {
        const tables = Array.from(document.querySelectorAll('table'));
        for (const table of tables) {
            if (table.textContent.includes('Top Turnover') || table.textContent.includes('SOHL')) {
                const rows = Array.from(table.querySelectorAll('tbody tr'));
                const top10 = [];
                for (const row of rows.slice(0, 10)) {
                    const cells = Array.from(row.querySelectorAll('td'));
                    if (cells.length >= 3) {
                        const symbol = cells[0].textContent.trim();
                        const turnover = cells[1].textContent.trim();
                        const price = cells[2].textContent.trim();
                        top10.push({symbol, turnover, price});
                    }
                }
                return top10;
            }
        }
        return [];
    }
    """)


def scrape_nepse(headless: bool = True) -> dict:
    executable_path = get_chromium_executable()
    browser_kwargs = {
        "headless": headless,
        "ignore_default_args": ["--enable-automation"],
        "args": ["--disable-gpu", "--no-sandbox"],
    }
    if executable_path is not None:
        browser_kwargs["executable_path"] = str(executable_path)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**browser_kwargs)
        context = browser.new_context(ignore_https_errors=True, user_agent=DEFAULT_USER_AGENT)
        page = context.new_page()
        page.goto(NEPSE_URL, wait_until="domcontentloaded", timeout=120000)
        page.wait_for_timeout(4000)
        page.wait_for_selector("table", state="attached", timeout=30000)

        data = {
            "url": page.url,
            "market_summary": parse_market_summary(page),
            "index": parse_index_data(page),
            "top_10": parse_top_10_turnover(page),
        }

        page.close()
        context.close()
        browser.close()

    return data


def clean_data(raw_data: dict) -> pd.DataFrame:
    """Clean and structure the scraped data into a pandas DataFrame."""
    top_10_data = raw_data.get("top_10", [])
    if top_10_data:
        # Create DataFrame from top 10 stocks
        df = pd.DataFrame(top_10_data)
        # Clean numeric columns
        df["turnover"] = df["turnover"].str.replace(',', '').astype(float)
        df["price"] = df["price"].str.replace(',', '').astype(float)
        return df
    
    # Fallback to market summary if no top 10
    market_summary = raw_data.get("market_summary", {})
    index_data = raw_data.get("index", {})

    # Clean market summary values
    cleaned_summary = {}
    for key, value in market_summary.items():
        # Remove commas and convert to float
        cleaned_value = re.sub(r'[^\d.]', '', value)
        try:
            cleaned_summary[key] = float(cleaned_value)
        except ValueError:
            cleaned_summary[key] = value  # Keep as string if not numeric

    # Clean index data
    cleaned_index = {}
    for key, value in index_data.items():
        if key == "summary":
            continue
        if isinstance(value, str):
            # Clean numeric strings
            cleaned_value = re.sub(r'[^\d.-]', '', value)
            try:
                cleaned_index[key] = float(cleaned_value)
            except ValueError:
                cleaned_index[key] = value
        else:
            cleaned_index[key] = value

    # Combine into DataFrame
    df_data = {**cleaned_summary, **cleaned_index}
    df = pd.DataFrame([df_data])
    return df


def analyze_data(df: pd.DataFrame) -> dict[str, Any]:
    """Perform basic analysis on the cleaned data."""
    analysis = {}

    # Basic statistics
    analysis["summary_stats"] = df.describe().to_dict()

    # Check for numeric columns
    numeric_cols = df.select_dtypes(include=[np.number]).columns

    if len(numeric_cols) > 0:
        analysis["numeric_columns"] = list(numeric_cols)
        analysis["correlations"] = df[numeric_cols].corr().to_dict() if len(numeric_cols) > 1 else {}
    else:
        analysis["numeric_columns"] = []
        analysis["correlations"] = {}

    # Market status analysis
    if "market_status" in df.columns:
        analysis["market_status"] = df["market_status"].mode().iloc[0] if not df["market_status"].empty else "Unknown"

    return analysis


def save_data(df: pd.DataFrame, raw_data: dict, output_dir: str = "data") -> None:
    """Save the cleaned data and raw data to files."""
    os.makedirs(output_dir, exist_ok=True)

    # Save cleaned data as CSV
    csv_path = f"{output_dir}/nepse_data.csv"
    df.to_csv(csv_path, index=False)
    print(f"Cleaned data saved to {csv_path}")

    # Save raw data as JSON
    json_path = f"{output_dir}/nepse_raw_data.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(raw_data, f, indent=2, ensure_ascii=False)
    print(f"Raw data saved to {json_path}")

    # Save analysis as JSON
    analysis = analyze_data(df)
    analysis_path = f"{output_dir}/nepse_analysis.json"
    with open(analysis_path, "w", encoding="utf-8") as f:
        json.dump(analysis, f, indent=2, ensure_ascii=False)
    print(f"Analysis saved to {analysis_path}")


def create_graphs(df: pd.DataFrame, output_dir: str = "graphs") -> None:
    """Create graphical representations of the data."""
    os.makedirs(output_dir, exist_ok=True)

    # Set style
    sns.set_style("whitegrid")
    plt.rcParams["figure.figsize"] = (12, 8)

    # Get numeric columns
    numeric_cols = df.select_dtypes(include=[np.number]).columns

    if len(df) > 1 and len(numeric_cols) > 1:
        # Correlation heatmap
        plt.figure(figsize=(10, 8))
        corr_matrix = df[numeric_cols].corr()
        sns.heatmap(corr_matrix, annot=True, cmap="coolwarm", center=0)
        plt.title("Correlation Heatmap of Top 10 Stocks Data")
        plt.tight_layout()
        plt.savefig(f"{output_dir}/correlation_heatmap.png")
        plt.close()

        # Scatter plot for turnover vs price
        if "turnover" in df.columns and "price" in df.columns:
            plt.figure(figsize=(10, 6))
            sns.scatterplot(data=df, x="price", y="turnover")
            plt.title("Scatter Plot: Price vs Turnover")
            plt.xlabel("Price")
            plt.ylabel("Turnover")
            plt.tight_layout()
            plt.savefig(f"{output_dir}/scatter_price_turnover.png")
            plt.close()

    # Bar chart for turnover by symbol
    if "turnover" in df.columns and "symbol" in df.columns:
        plt.figure(figsize=(12, 6))
        sns.barplot(data=df, x="symbol", y="turnover")
        plt.title("Top 10 Stocks by Turnover")
        plt.ylabel("Turnover")
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()
        plt.savefig(f"{output_dir}/turnover_bar.png")
        plt.close()

    # Pie chart for turnover share
    if "turnover" in df.columns and "symbol" in df.columns:
        plt.figure(figsize=(10, 8))
        plt.pie(df["turnover"], labels=df["symbol"], autopct='%1.1f%%', startangle=140)
        plt.title("Turnover Share of Top 10 Stocks")
        plt.axis('equal')
        plt.tight_layout()
        plt.savefig(f"{output_dir}/turnover_pie.png")
        plt.close()

    # Histogram for price distribution
    if "price" in df.columns:
        plt.figure(figsize=(10, 6))
        sns.histplot(df["price"], bins=10, kde=True)
        plt.title("Price Distribution of Top 10 Stocks")
        plt.xlabel("Price")
        plt.ylabel("Frequency")
        plt.tight_layout()
        plt.savefig(f"{output_dir}/price_histogram.png")
        plt.close()

    # Box plot for turnover
    if "turnover" in df.columns:
        plt.figure(figsize=(8, 6))
        sns.boxplot(y=df["turnover"])
        plt.title("Box Plot of Turnover")
        plt.ylabel("Turnover")
        plt.tight_layout()
        plt.savefig(f"{output_dir}/turnover_boxplot.png")
        plt.close()

    print(f"Graphs saved to {output_dir}/")


def main():
    """Main function to scrape, clean, analyze, and visualize NEPSE data."""
    print("Scraping NEPSE data...")
    raw_data = scrape_nepse(headless=True)

    print("Cleaning data...")
    cleaned_df = clean_data(raw_data)

    print("Analyzing data...")
    analysis = analyze_data(cleaned_df)

    print("Saving data...")
    save_data(cleaned_df, raw_data)

    print("Creating graphs...")
    create_graphs(cleaned_df)

    print("\nRaw Data:")
    print(json.dumps(raw_data, indent=2, ensure_ascii=False))

    print("\nCleaned Data:")
    print(cleaned_df.to_string())

    print("\nAnalysis:")
    print(json.dumps(analysis, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
