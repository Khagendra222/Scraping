# NEPSE Web Scraper with Data Analysis and Visualization

A comprehensive Python script to scrape live market data from the Nepal Stock Exchange (NEPSE) website, clean and analyze the data, and generate graphical representations.

## Features

- **Web Scraping**: Extracts  market data from NEPSE using browser automation
- **Data Cleaning**: Processes and cleans scraped data (removes commas, converts to numeric types)
- **Data Analysis**: Performs statistical analysis and correlation studies
- **Graphical Visualization**: Creates charts and graphs for market insights
- **Data Export**: Saves cleaned data, raw data, and analysis results to files
- **Market Summary**: Retrieves turnover, traded shares, transactions, scrips traded, and market capitalization
- **Index Data**: Captures NEPSE index value, change, percentage change, market status, and timestamp

## Requirements

- Python 3.8+
- Playwright with Chromium browser
- Data analysis libraries: pandas, matplotlib, seaborn, numpy

## Installation

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Install Playwright browsers:
   ```bash
   python -m playwright install
   ```

## Usage

Run the complete pipeline (scraping, cleaning, analysis, and visualization):
```bash
python scrape.py
```

This will:
- Scrape data from NEPSE
- Clean and structure the data
- Perform basic analysis
- Save data to the `data/` directory
- Generate graphs in the `graphs/` directory
- Display results in the console

## Configuration

- Set `NEPSE_CHROMIUM_EXECUTABLE` environment variable to specify a custom Chromium path
- Modify `headless` parameter in `scrape_nepse()` for browser visibility during development

## Output

### Console Output
- Raw scraped data (JSON)
- Cleaned data (DataFrame)
- Analysis results (statistics, correlations)

### Saved Files
- `data/nepse_data.csv`: Cleaned market data in CSV format
- `data/nepse_raw_data.json`: Raw scraped data in JSON format
- `data/nepse_analysis.json`: Analysis results in JSON format

### Generated Graphs
- `graphs/correlation_heatmap.png`: Correlation heatmap of numeric market data
- `graphs/market_summary_bar.png`: Bar chart of market summary statistics
- `graphs/index_change_bar.png`: Visualization of NEPSE index and change

## Functions

- `scrape_nepse(headless=True)`: Scrapes data from NEPSE website
- `clean_data(raw_data)`: Cleans and structures data into pandas DataFrame
- `analyze_data(df)`: Performs statistical analysis
- `save_data(df, raw_data, output_dir="data")`: Saves cleaned data, raw data, and analysis to files
- `create_graphs(df, output_dir="graphs")`: Generates visualizations

## Data Structure

```json
{
  "url": "https://www.nepalstock.com/",
  "market_summary": {
    "TOTAL TURNOVER RS": "4,265,390,204.72",
    "TOTAL TRADED SHARES": "10,074,524",
    "TOTAL TRANSACTIONS": "68,635",
    "TOTAL SCRIPS TRADED": "341",
    "TOTAL MARKET CAPITALIZATION RS": "4,611,947,790,067.5",
    "TOTAL FLOAT MARKET CAPITALIZATION RS": "1,538,620,745,873.3"
  },
  "index": {
    "index": "2,704.08",
    "change": "-34.63",
    "change_percent": "-1.26%",
    "market_status": "MARKET CLOSED",
    "market_date": "May 4 | 3:00 PM",
    "summary": {
      "Total Turnover Rs": "4,265,390,204.72",
      "Total Traded Shares": "10,074,524"
    }
  }
}
```

## Notes

- The scraper uses browser automation to handle the dynamic JavaScript-rendered content
- HTTPS certificate validation is bypassed for compatibility
- Data extraction relies on CSS selectors that may change if the website is updated
- Graphs are saved as PNG files in the `graphs/` directory
- Cleaned data is saved as CSV in the `data/` directory for easy import into other tools