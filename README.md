# Competitor Analysis POC

A Proof of Concept (POC) demonstrating an AI-powered competitor analysis pipeline. This project scrapes real-world credit card offers, synthesizes them with local demographic data (Hong Kong Census 2021), and uses Large Language Models (LLMs) to automatically generate consumer personas and a competitor analysis matrix.

## Features

- **Automated Web Scraping**: Extracts modern, lazy-loaded credit card offers from MoneyHero using `Playwright` and `BeautifulSoup`.
- **Data-Driven Personas**: Uses first-party simulated demographic data (HK Census 2021) to generate realistic consumer personas via LLM.
- **AI Competitor Analysis**: Leverages LLMs to synthesize persona data and scraped products, creating a comprehensive competitor analysis matrix that identifies direct vs. indirect competitors and market saturation.

## Repository Structure

- `web_content_link_scraper.py`: Playwright-based scraper built to handle JavaScript-rendered content, lazy-loading, and extract specific credit card product details.
- `week1_project.ipynb`: The main Jupyter Notebook orchestrating data ingestion, persona generation, and competitor analysis using the OpenAI API.
- `HK census data 2021.csv`: Sample demographic data used to ground the LLM persona generation.
- `Competitor analysis demo.mp4`: Video demonstration of the pipeline in action.

## Prerequisites

To run this project, you will need an API key configured for OpenAI (or Poe, as used in the notebook).

## Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd competitor_analysis_poc
   ```

2. **Install dependencies:**
   It is recommended to use a virtual environment.
   ```bash
   pip install -r requirements.txt
   ```

3. **Install Playwright Browsers:**
   ```bash
   playwright install chromium
   ```

4. **Environment Variables:**
   Create a `.env` file in the root directory and add your API key:
   ```env
   POE_KEY=your_api_key_here
   ```

## Usage

1. Launch Jupyter Notebook or Jupyter Lab:
   ```bash
   jupyter notebook
   ```
2. Open `week1_project.ipynb` and run the cells sequentially. 
3. The notebook will:
   - Scrape the latest credit card data.
   - Load the HK Census demographic data.
   - Generate demographic personas (configured to use a reasoning model like `gpt-5.1`).
   - Output a detailed Competitor Analysis Matrix in Markdown format (configured to use a stronger reasoning model like `gpt-5.5`).

## Demo

A demonstration video (`Competitor analysis demo.mp4`) is included in the repository showcasing the end-to-end execution and output of the notebook.
