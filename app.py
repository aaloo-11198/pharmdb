import os
import time
import logging
import requests
from flask import Flask, render_template, jsonify, request
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
GOOGLE_SHEET_JSON_URL = os.getenv("GOOGLE_SHEET_JSON_URL", "")
CACHE_DURATION = int(os.getenv("CACHE_DURATION_SECONDS", "300"))

# Cache storage with precise multi-column faceted search indexing
_cache = {
    "data": None,
    "last_fetched": 0,
    "is_fallback": False
}

# Fallback Mock Data
FALLBACK_DATA = [
    {
        "id": 1,
        "sheet_tab": "Hospitals Directory",
        "Hospital Name": "City General Hospital",
        "City": "Dehradun",
        "State": "Uttarakhand",
        "Bed Capacity": 500,
        "24/7 Emergency": "Yes",
        "Phone": "0135-2663000"
    },
    {
        "id": 2,
        "sheet_tab": "Major Brands & Manufacturers",
        "Brand Name": "Lipitor",
        "Generic Name": "Atorvastatin Calcium",
        "Manufacturer": "Pfizer Global",
        "Category": "Cardiovascular",
        "Patient Use": "Lowers bad cholesterol and triglycerides.",
        "Status": "In Stock"
    }
]

def fetch_google_sheet_data():
    """Fetches and pre-indexes multi-tab JSON data with exact column-value mapping."""
    global _cache
    current_time = time.time()
    
    if _cache["data"] is not None and (current_time - _cache["last_fetched"]) < CACHE_DURATION:
        return _cache["data"], _cache["is_fallback"]

    if not GOOGLE_SHEET_JSON_URL:
        logger.warning("GOOGLE_SHEET_JSON_URL not set. Using fallback sample dataset.")
        _cache["data"] = FALLBACK_DATA
        _cache["last_fetched"] = current_time
        _cache["is_fallback"] = True
        return _cache["data"], True

    try:
        logger.info(f"Fetching multi-tab data from Google Sheet JSON URL: {GOOGLE_SHEET_JSON_URL}")
        response = requests.get(GOOGLE_SHEET_JSON_URL, timeout=15)
        response.raise_for_status()
        
        records = response.json()
        if not isinstance(records, list) or len(records) == 0:
            logger.warning("Google Sheet returned empty or invalid JSON list. Using fallback.")
            return FALLBACK_DATA, True

        neglected_tabs = ["Search Engine", "Quick Lookup", "Interactive Quiz"]

        formatted_records = []
        for idx, row in enumerate(records):
            tab_name = str(row.get("sheet_tab", "General")).strip()
            
            if tab_name in neglected_tabs:
                continue
                
            values_str = " ".join(str(v) for v in row.values() if v)
            if "PHARMDB" in values_str.upper() or "UNIVERSAL SEARCH" in values_str.upper() or "1-TO-1" in values_str.upper():
                continue
                
            record = dict(row)
            record["id"] = idx + 1
            record["sheet_tab"] = tab_name
            
            # Build precise column mapping for faceted search
            column_vector = {}
            for col_key, col_val in record.items():
                if col_val is not None and str(col_val).strip() != "":
                    column_vector[col_key.strip()] = str(col_val).strip()
            
            record["_column_vector"] = column_vector
            formatted_records.append(record)
            
        _cache["data"] = formatted_records
        _cache["last_fetched"] = current_time
        _cache["is_fallback"] = False
        logger.info(f"Successfully loaded and faceted {len(formatted_records)} records.")
        return formatted_records, False

    except Exception as e:
        logger.error(f"Error fetching Google Sheet: {e}. Falling back to sample data.")
        if _cache["data"] is not None:
            return _cache["data"], _cache["is_fallback"]
        return FALLBACK_DATA, True

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/drugs", methods=["GET"])
def get_drugs():
    data, is_fallback = fetch_google_sheet_data()
    
    query = request.args.get("q", "").strip().lower()
    tab_filter = request.args.get("tab", "all").strip()
    col_filter = request.args.get("col", "all").strip()
    
    tabs = sorted(list(set(str(d.get("sheet_tab", "General")) for d in data if d.get("sheet_tab"))))
    
    # Collect all unique column names, filtering out noise columns
    all_columns = set()
    for d in data:
        if "_column_vector" in d:
            for k in d["_column_vector"].keys():
                if not k.lower().startswith("column_"):
                    all_columns.add(k)
    available_columns = sorted(list(all_columns))

    # Lazy load empty state
    if not query and tab_filter == "all" and col_filter == "all" and not is_fallback:
        return jsonify({
            "success": True,
            "count": 0,
            "total": len(data),
            "is_fallback": is_fallback,
            "tabs": tabs,
            "available_columns": available_columns,
            "data": [],
            "message": "Type keywords to search."
        })

    filtered = data

    # Filter by Tab
    if tab_filter and tab_filter != "all":
        filtered = [d for d in filtered if str(d.get("sheet_tab", "")) == tab_filter]
    
    # INTELLIGENT MATCHING & COLUMN PREFERENCE DISPLAY:
    matched_results = []
    keywords = query.split() if query else []

    for d in filtered:
        col_vector = d.get("_column_vector", {})
        
        # Check if keyword matches ANYWHERE in this record's vector
        row_text = " ".join(str(v).lower() for v in col_vector.values())
        if keywords and not all(kw in row_text for kw in keywords):
            continue
            
        matched_fields = {}
        if col_filter != "all":
            found_key = next((k for k in col_vector if k.lower() == col_filter.lower()), None)
            if found_key:
                matched_fields[found_key] = col_vector[found_key]
            else:
                matched_fields[col_filter] = "N/A (Column absent in this record)"
        else:
            # Fallback to key identifying fields + search context
            for c_name, c_val in col_vector.items():
                if not c_name.lower().startswith("column_"):
                    matched_fields[c_name] = c_val

        matched_results.append((100, dict(d, _matched_fields=matched_fields)))
        
    filtered = [item[1] for item in matched_results]
        
    return jsonify({
        "success": True,
        "count": len(filtered[:40]),
        "total_matched": len(filtered),
        "total": len(data),
        "is_fallback": is_fallback,
        "tabs": tabs,
        "available_columns": available_columns,
        "data": filtered[:40]
    })

@app.route("/api/refresh", methods=["POST"])
def refresh_cache():
    global _cache
    _cache["data"] = None
    _cache["last_fetched"] = 0
    data, is_fallback = fetch_google_sheet_data()
    return jsonify({
        "success": True,
        "message": "Cache refreshed successfully",
        "count": len(data),
        "is_fallback": is_fallback
    })

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("DEBUG", "True").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
