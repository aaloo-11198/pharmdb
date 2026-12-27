# Pharmacy Drug Search Engine

A professional, high-performance web application built with **Flask** and **Tailwind CSS** designed to act as a lightning-fast search engine for pharmacy drug inventories, brands, manufacturers, and hospital suppliers sourced directly from Google Sheets.

---

## Features

- **Google Sheets Integration**: Automatically fetches data from your published Google Sheet (via CSV or JSON) with smart in-memory caching.
- **Robust Fallback Mode**: Includes built-in mock sample data so the app works instantly even before connecting your spreadsheet.
- **Instant Live Search**: Filter across all columns (Brand Name, Generic Name, Manufacturer, Hospital, Category, Dosage, Price, etc.) in real-time.
- **Advanced Filtering & Sorting**: Filter by category/manufacturer and sort results dynamically.
- **Detailed Modal View**: Click on any drug record to inspect comprehensive details.
- **Professional Git Tagging**: Version-controlled following semantic versioning practices.

---

## Project Structure

```text
pharmdb/
├── app.py                # Flask application, Google Sheets fetcher & API endpoints
├── requirements.txt      # Python dependencies
├── .env                  # Configuration (Google Sheet CSV URL)
├── .gitignore            # Git ignore rules
├── static/
│   └── css/              # Tailwind compiled or custom stylesheets
└── templates/
    └── index.html        # Responsive Single Page Dashboard & Search Engine UI
```

---

## Quick Start & Installation

### 1. Clone & Set Up Virtual Environment
```bash
git clone <your-repository-url>
cd pharmdb

python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Your Google Sheet Link
1. Open your Google Sheets workbook containing the drug dataset.
2. Go to **File > Share > Publish to web**.
3. Under the dropdowns, select the specific sheet (e.g., `Sheet1`) and choose **Comma-separated values (.csv)**.
4. Click **Publish** and copy the generated link.
5. Create a `.env` file in the project root:
   ```env
   GOOGLE_SHEET_CSV_URL=https://docs.google.com/spreadsheets/d/.../export?format=csv
   CACHE_DURATION_SECONDS=300
   ```
   *(If no `.env` or URL is provided, the app will automatically run with high-quality sample pharmacy data for testing).*

### 4. Run the Application
```bash
python app.py
```
Open your browser and navigate to: `http://127.0.0.1:5000`

---

## Professional Git Workflow & Tagging

This repository follows semantic versioning and professional commit practices:
- `v0.1.0-init`: Initial repository setup and git config.
- `v0.2.0-core`: Core Flask application with Google Sheets CSV integration and caching.
- `v0.3.0-ui`: Modern Tailwind CSS search engine interface with live filtering and detail modal.

To tag new releases:
```bash
git tag -a v1.0.0 -m "Release version 1.0.0: Production-ready pharmacy search engine"
git push origin main --tags
```
