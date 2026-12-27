import os
import time
import logging
import pandas as pd
import requests
from flask import Flask, render_template, jsonify, request
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
GOOGLE_SHEET_CSV_URL = os.getenv("GOOGLE_SHEET_CSV_URL", "")
CACHE_DURATION = int(os.getenv("CACHE_DURATION_SECONDS", "300"))

# Cache storage
_cache = {
    "data": None,
    "last_fetched": 0,
    "is_fallback": False
}

# Fallback Mock Data representing a pharmacy inventory dataset
FALLBACK_DATA = [
    {
        "id": 1,
        "brand_name": "Paracetamol Extra",
        "generic_name": "Paracetamol + Caffeine",
        "category": "Analgesic / Antipyretic",
        "dosage": "500mg / 65mg",
        "manufacturer": "PharmaCorp Ltd",
        "hospital_supplier": "City General Hospital Depot",
        "batch_no": "PCX-9021",
        "stock": 1420,
        "unit_price": 0.15,
        "status": "In Stock"
    },
    {
        "id": 2,
        "brand_name": "Amoxicillin-Mepha",
        "generic_name": "Amoxicillin Trihydrate",
        "category": "Antibiotic",
        "dosage": "250mg Capsules",
        "manufacturer": "BioHealth Labs",
        "hospital_supplier": "St. Jude Medical Supplies",
        "batch_no": "AMX-4412",
        "stock": 850,
        "unit_price": 0.45,
        "status": "In Stock"
    },
    {
        "id": 3,
        "brand_name": "Lipitor",
        "generic_name": "Atorvastatin Calcium",
        "category": "Cardiovascular",
        "dosage": "20mg Tablet",
        "manufacturer": "Pfizer Global",
        "hospital_supplier": "Metro Central Hospital",
        "batch_no": "LIP-7730",
        "stock": 320,
        "unit_price": 1.20,
        "status": "Low Stock"
    },
    {
        "id": 4,
        "brand_name": "Glucophage",
        "generic_name": "Metformin Hydrochloride",
        "category": "Antidiabetic",
        "dosage": "850mg Tablet",
        "manufacturer": "Merck Healthcare",
        "hospital_supplier": "County Health Logistics",
        "batch_no": "GLU-1092",
        "stock": 2100,
        "unit_price": 0.30,
        "status": "In Stock"
    },
    {
        "id": 5,
        "brand_name": "Ventolin HFA",
        "generic_name": "Salbutamol Sulfate",
        "category": "Respiratory",
        "dosage": "100mcg Inhaler",
        "manufacturer": "GSK Pharmaceuticals",
        "hospital_supplier": "Regional Respiratory Center",
        "batch_no": "VEN-5541",
        "stock": 0,
        "unit_price": 8.50,
        "status": "Out of Stock"
    },
    {
        "id": 6,
        "brand_name": "Augmentin",
        "generic_name": "Amoxicillin / Clavulanate Potassium",
        "category": "Antibiotic",
        "dosage": "625mg Tablet",
        "manufacturer": "GSK Pharmaceuticals",
        "hospital_supplier": "City General Hospital Depot",
        "batch_no": "AUG-8839",
        "stock": 610,
        "unit_price": 1.10,
        "status": "In Stock"
    },
    {
        "id": 7,
        "brand_name": "Omeprazole-Ratiopharm",
        "generic_name": "Omeprazole",
        "category": "Gastrointestinal",
        "dosage": "20mg Capsule",
        "manufacturer": "Teva Pharmaceuticals",
        "hospital_supplier": "St. Jude Medical Supplies",
        "batch_no": "OMP-3321",
        "stock": 940,
        "unit_price": 0.25,
        "status": "In Stock"
    },
    {
        "id": 8,
        "brand_name": "Nurofen Pro",
        "generic_name": "Ibuprofen Lysine",
        "category": "Anti-inflammatory",
        "dosage": "400mg Caplets",
        "manufacturer": "Reckitt Benckiser",
        "hospital_supplier": "Metro Central Hospital",
        "batch_no": "NUR-6623",
        "stock": 1150,
        "unit_price": 0.40,
        "status": "In Stock"
    }
]

def fetch_google_sheet_data():
    """Fetches CSV data from Google Sheets with caching and fallback."""
    global _cache
    current_time = time.time()
    
    # Return cached data if valid
    if _cache["data"] is not None and (current_time - _cache["last_fetched"]) < CACHE_DURATION:
        return _cache["data"], _cache["is_fallback"]

    if not GOOGLE_SHEET_CSV_URL:
        logger.warning("GOOGLE_SHEET_CSV_URL not set. Using fallback sample dataset.")
        _cache["data"] = FALLBACK_DATA
        _cache["last_fetched"] = current_time
        _cache["is_fallback"] = True
        return _cache["data"], True

    try:
        logger.info(f"Fetching data from Google Sheet URL: {GOOGLE_SHEET_CSV_URL}")
        response = requests.get(GOOGLE_SHEET_CSV_URL, timeout=10)
        response.raise_for_status()
        
        # Read CSV using pandas
        from io import StringIO
        df = pd.read_csv(StringIO(response.text))
        
        # Clean columns (lowercase and replace spaces with underscores)
        df.columns = [str(c).strip().lower().replace(" ", "_").replace("-", "_") for c in df.columns]
        
        # Replace NaN values with empty strings or defaults
        df = df.fillna("")
        
        # Convert to dictionary records
        records = df.to_dict(orient="records")
        
        # Ensure standard fields exist or map them gracefully
        formatted_records = []
        for idx, row in enumerate(records):
            record = {
                "id": idx + 1,
                "brand_name": row.get("brand_name") or row.get("brand") or row.get("name") or f"Drug #{idx+1}",
                "generic_name": row.get("generic_name") or row.get("generic") or row.get("active_ingredient") or "N/A",
                "category": row.get("category") or row.get("therapeutic_class") or "General",
                "dosage": row.get("dosage") or row.get("strength") or "N/A",
                "manufacturer": row.get("manufacturer") or row.get("maker") or "Unknown",
                "hospital_supplier": row.get("hospital_supplier") or row.get("hospital") or row.get("supplier") or "General Depot",
                "batch_no": row.get("batch_no") or row.get("batch") or f"BATCH-{1000+idx}",
                "stock": row.get("stock") if row.get("stock") != "" else 100,
                "unit_price": row.get("unit_price") or row.get("price") or 0.00,
                "status": row.get("status") or "In Stock"
            }
            formatted_records.append(record)
            
        _cache["data"] = formatted_records
        _cache["last_fetched"] = current_time
        _cache["is_fallback"] = False
        logger.info(f"Successfully loaded {len(formatted_records)} records from Google Sheet.")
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
    category = request.args.get("category", "").strip().lower()
    manufacturer = request.args.get("manufacturer", "").strip().lower()
    
    filtered = data
    
    if query:
        filtered = [
            d for d in filtered if 
            query in str(d.get("brand_name", "")).lower() or
            query in str(d.get("generic_name", "")).lower() or
            query in str(d.get("manufacturer", "")).lower() or
            query in str(d.get("hospital_supplier", "")).lower() or
            query in str(d.get("category", "")).lower() or
            query in str(d.get("batch_no", "")).lower()
        ]
        
    if category and category != "all":
        filtered = [d for d in filtered if str(d.get("category", "")).lower() == category]
        
    if manufacturer and manufacturer != "all":
        filtered = [d for d in filtered if str(d.get("manufacturer", "")).lower() == manufacturer]
        
    # Extract unique categories and manufacturers for filter dropdowns
    categories = sorted(list(set(str(d.get("category", "General")) for d in data)))
    manufacturers = sorted(list(set(str(d.get("manufacturer", "Unknown")) for d in data)))
    
    return jsonify({
        "success": True,
        "count": len(filtered),
        "total": len(data),
        "is_fallback": is_fallback,
        "categories": categories,
        "manufacturers": manufacturers,
        "data": filtered
    })

@app.route("/api/refresh", methods=["POST"])
def refresh_cache():
    """Forces cache invalidation to pull fresh data from Google Sheets."""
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
