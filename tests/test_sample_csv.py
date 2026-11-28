"""End-to-end test: load sample CSV, score it, verify no DB leakage."""
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

if os.name == "nt":
    for p in sys.path:
        candidate = Path(p) / "sklearn" / ".libs"
        if candidate.exists():
            try:
                os.add_dll_directory(str(candidate.resolve()))
            except Exception:
                pass

import pandas as pd
import sqlite3
from backend.services.engine_service import get_engine_service

print("=" * 60)
print("  SAMPLE CSV END-TO-END TEST")
print("=" * 60)

# 1. Load CSV
csv_path = PROJECT_ROOT / "data" / "retainiq_sample_customers.csv"
df = pd.read_csv(csv_path)
print(f"1. Loaded CSV: {len(df)} rows")
assert len(df) == 40, f"Expected 40 rows, got {len(df)}"
print(f"   Columns: {list(df.columns)}")

# 2. Verify all columns
srv = get_engine_service()
required = srv.engine.feature_names
missing = [c for c in required if c not in df.columns]
assert len(missing) == 0, f"Missing columns: {missing}"
print("2. All required model columns present")

# 3. Score without saving
scored = srv.engine.predict_batch(df, save_to_db=False)
assert len(scored) == 40
print(f"3. Scored {len(scored)} records (save_to_db=False)")

# 4. Segment distribution
print("4. Segment distribution:")
for seg, cnt in scored["customer_segment"].value_counts().items():
    print(f"   {seg}: {cnt}")

# 5. No DEMO_ records in database
db_path = PROJECT_ROOT / "data" / "database" / "retainiq.db"
conn = sqlite3.connect(str(db_path))
cursor = conn.cursor()
cursor.execute("SELECT COUNT(*) FROM customer_predictions WHERE customer_id LIKE 'DEMO_%'")
demo_count = cursor.fetchone()[0]
conn.close()
assert demo_count == 0, f"Found {demo_count} DEMO records in DB!"
print(f"5. DEMO records in database: {demo_count} (confirmed zero)")

# 6. Stats
print(f"6. CLV range: ${scored['predicted_clv'].min():.2f} - ${scored['predicted_clv'].max():.2f}")
print(f"   Churn range: {scored['churn_probability'].min()*100:.1f}% - {scored['churn_probability'].max()*100:.1f}%")
print(f"   Mean CLV: ${scored['predicted_clv'].mean():.2f}")
print(f"   Mean Churn: {scored['churn_probability'].mean()*100:.1f}%")

# 7. Verify customer_id prefix
for cid in scored["customer_id"]:
    assert str(cid).startswith("DEMO_"), f"Unexpected customer_id: {cid}"
print("7. All customer IDs have DEMO_ prefix")

# 8. Verify all values are valid (no NaN in predictions)
assert scored["predicted_clv"].notna().all(), "NaN in predicted_clv"
assert scored["churn_probability"].notna().all(), "NaN in churn_probability"
assert scored["customer_segment"].notna().all(), "NaN in customer_segment"
assert scored["recommended_action"].notna().all(), "NaN in recommended_action"
print("8. All prediction outputs are valid (no NaN)")

print("=" * 60)
print("  ALL SAMPLE CSV TESTS PASSED!")
print("=" * 60)
