"""Comprehensive end-to-end verification script for RetainIQ."""


from pathlib import Path
import io
import sys
import os

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Ensure Windows C-runtime DLLs for scikit-learn are registered
if os.name == "nt":
    for p in sys.path:
        candidate = Path(p) / "sklearn" / ".libs"
        if candidate.exists():
            try:
                os.add_dll_directory(str(candidate.resolve()))
            except Exception:
                pass

import pandas as pd
import numpy as np

print("=" * 70)
print("  RETAINIQ: FINAL SYSTEM VERIFICATION SUITE")
print("=" * 70)

# 1. FILE INTEGRITY CHECK
print("\n[CHECK 1/8] Verifying File Structure & Artifacts...")
required_files = [
    "data/raw/Online Retail.xlsx",
    "data/processed/cleaned_transactions.csv",
    "data/processed/customer_features_snapshot.csv",
    "data/processed/customer_features_train.csv",
    "data/processed/customer_targets_train.csv",
    "data/database/retainiq.db",
    "models/churn_model.joblib",
    "models/clv_model.joblib",
    "src/__init__.py",
    "src/data_loader.py",
    "src/data_cleaner.py",
    "src/feature_engineering.py",
    "src/pipeline.py",
    "src/churn_model.py",
    "src/clv_model.py",
    "src/action_engine.py",
    "src/database.py",
    "src/integration.py",
    "app/app.py",
    "app/components/ui.py",
    "app/components/charts.py",
    "app/pages/executive_dashboard.py",
    "app/pages/customer_lookup.py",
    "app/pages/customer_simulation.py",
    "app/pages/batch_scoring.py",
    "app/pages/prediction_history.py",
    ".streamlit/config.toml",
    "conftest.py",
    "requirements.txt",
    "README.md"
]

missing_files = []
for f in required_files:
    p = Path(f)
    if not p.exists():
        missing_files.append(f)
        print(f"  ❌ Missing: {f}")
    else:
        print(f"  ✓ Found: {f} ({p.stat().st_size:,} bytes)")

if missing_files:
    raise FileNotFoundError(f"Verification Failed: Missing {len(missing_files)} files: {missing_files}")
print("  -> File integrity verified: All 29 required files present.")

# 2. MODULE IMPORTS CHECK
print("\n[CHECK 2/8] Verifying All Module Imports...")
try:
    import src.data_loader as dl
    import src.data_cleaner as dc
    import src.feature_engineering as fe
    import src.pipeline as pl
    import src.churn_model as cm
    import src.clv_model as clvm
    import src.action_engine as ae
    import src.database as db
    import src.integration as itg
    import app.components.ui as ui
    import app.components.charts as charts
    print("  ✓ All source and app modules imported cleanly.")
except Exception as e:
    print(f"  ❌ Import error: {e}")
    sys.exit(1)

# 3. MODEL ARTIFACTS CHECK
print("\n[CHECK 3/8] Verifying ML Model Artifacts & Inference Pipeline...")
try:
    import joblib
    churn_art = joblib.load("models/churn_model.joblib")
    clv_art = joblib.load("models/clv_model.joblib")

    print(f"  ✓ Churn Model loaded: {churn_art['model_name']} (ROC-AUC: {churn_art['metrics']['roc_auc']})")
    print(f"  ✓ CLV Model loaded: {clv_art['model_name']} (MAE: ${clv_art['metrics']['mae']})")

    assert "pipeline" in churn_art and hasattr(churn_art["pipeline"], "predict_proba")
    assert "pipeline" in clv_art and hasattr(clv_art["pipeline"], "predict")
    print("  -> Models and fitted preprocessors verified.")
except Exception as e:
    print(f"  ❌ Model artifact error: {e}")
    sys.exit(1)

# 4. ACTION ENGINE & SQLITE DATABASE CHECK
print("\n[CHECK 4/8] Verifying Action Engine & SQLite Database...")
try:
    from src.database import DatabaseManager
    from src.action_engine import ActionEngine

    db_mgr = DatabaseManager()
    summary = db_mgr.get_segment_summary()
    total_db_records = len(db_mgr.get_all_predictions())

    print(f"  ✓ SQLite Database connected: {total_db_records:,} customer records found.")
    print("  ✓ Segment Distribution in Database:")
    for _, row in summary.iterrows():
        print(f"      - {row['customer_segment']}: {row['total_customers']} accounts (Avg CLV: ${row['avg_predicted_clv']:,.2f}, Churn Risk: {row['avg_churn_risk']*100:.1f}%)")

    assert total_db_records > 0, "No records found in database!"
except Exception as e:
    print(f"  ❌ Database verification error: {e}")
    sys.exit(1)

# 5. SINGLE CUSTOMER LOOKUP VERIFICATION
print("\n[CHECK 5/8] Verifying Single Customer 360° Lookup...")
test_cids = ["17850", "17511", "18241", "16494"]
for cid in test_cids:
    rec = db_mgr.get_customer_prediction(cid)
    assert rec is not None, f"Customer {cid} not found!"
    print(f"  ✓ Customer {cid}: Segment='{rec['customer_segment']}', CLV=${rec['predicted_clv']:,.2f}, Churn={rec['churn_probability']*100:.1f}%")
    print(f"      Action: '{rec['recommended_action']}'")
    assert len(rec['action_explanation']) > 20

# 6. WHAT-IF CUSTOMER SIMULATION VERIFICATION
print("\n[CHECK 6/8] Verifying What-If Customer Simulation Engine...")
engine = itg.RetainIQEngine()

baseline_features = {
    "recency_days": 180.0,
    "frequency": 2,
    "monetary_value": 150.0,
    "tenure_days": 200.0,
    "avg_order_value": 75.0,
    "avg_units_per_order": 20.0,
    "product_diversity": 5,
    "discount_dependency": 0.50,
    "avg_purchase_interval_days": 45.0
}
sim_before = engine.predict_single_customer("SIM_TEST", baseline_features, save_to_db=False)

# Simulate improved engagement: recent purchase, higher frequency, higher spend
improved_features = baseline_features.copy()
improved_features["recency_days"] = 5.0
improved_features["frequency"] = 15
improved_features["monetary_value"] = 3500.0
improved_features["avg_order_value"] = 233.0
sim_after = engine.predict_single_customer("SIM_TEST", improved_features, save_to_db=False)

print(f"  ✓ Before Intervention: Churn={sim_before['churn_probability']*100:.1f}%, CLV=${sim_before['predicted_clv']:,.2f}, Segment='{sim_before['customer_segment']}'")
print(f"  ✓ After Intervention:  Churn={sim_after['churn_probability']*100:.1f}%, CLV=${sim_after['predicted_clv']:,.2f}, Segment='{sim_after['customer_segment']}'")
assert sim_after['churn_probability'] < sim_before['churn_probability'], "Simulation failed: Churn risk did not decrease with higher engagement!"
assert sim_after['predicted_clv'] > sim_before['predicted_clv'], "Simulation failed: CLV did not increase with higher spend!"

# Verify real database was NOT modified
assert db_mgr.get_customer_prediction("SIM_TEST") is None, "Simulation contaminated real database records!"
print("  ✓ Database safety confirmed: Real database was NOT written during simulation.")

# 7. BATCH CSV SCORING & EXPORT VERIFICATION
print("\n[CHECK 7/8] Verifying Batch CSV Scoring Pipeline...")
batch_sample = pd.DataFrame([
    {
        "customer_id": "BATCH_01",
        "recency_days": 10.0,
        "frequency": 10,
        "monetary_value": 4000.0,
        "tenure_days": 300.0,
        "avg_order_value": 400.0,
        "avg_units_per_order": 70.0,
        "product_diversity": 50,
        "discount_dependency": 0.2,
        "avg_purchase_interval_days": 25.0
    },
    {
        "customer_id": "BATCH_02",
        "recency_days": 250.0,
        "frequency": 1,
        "monetary_value": 50.0,
        "tenure_days": 250.0,
        "avg_order_value": 50.0,
        "avg_units_per_order": 5.0,
        "product_diversity": 2,
        "discount_dependency": 0.7,
        "avg_purchase_interval_days": 0.0
    }
])

scored_batch = engine.predict_batch(batch_sample, save_to_db=False)
assert len(scored_batch) == 2
assert "predicted_clv" in scored_batch.columns
assert "churn_probability" in scored_batch.columns
assert "customer_segment" in scored_batch.columns
assert "recommended_action" in scored_batch.columns
assert "action_explanation" in scored_batch.columns

csv_export_bytes = scored_batch.to_csv(index=False).encode("utf-8")
assert len(csv_export_bytes) > 200
print(f"  ✓ Batch scored {len(scored_batch)} customers successfully.")
print(f"  ✓ Scored CSV export verified ({len(csv_export_bytes):,} bytes).")

# 8. PREDICTION HISTORY & FILTERING VERIFICATION
print("\n[CHECK 8/8] Verifying Prediction History & Filter Queries...")
df_all = db_mgr.get_all_predictions()

# Test segment filter
champions = df_all[df_all["customer_segment"] == "Champions"]
assert len(champions) > 0, "Champion segment filter returned 0 records!"

# Test churn range filter
high_churn = df_all[df_all["churn_probability"] >= 0.50]
assert len(high_churn) > 0, "High churn filter returned 0 records!"

# Test search filter
sample_id = df_all.iloc[0]["customer_id"]
searched = df_all[df_all["customer_id"].astype(str).str.contains(sample_id)]
assert len(searched) >= 1, "Customer ID search filter returned 0 records!"

print(f"  ✓ Filter tests passed: Champions ({len(champions):,}), High Risk ({len(high_churn):,}), ID Search ('{sample_id}' -> {len(searched)} matches).")

print("\n" + "=" * 70)
print("  ALL 8 VERIFICATION CHECKS PASSED SUCCESSFULLY!")
print("=" * 70)
