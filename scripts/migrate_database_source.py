"""Database migration script: Add data_source column and classify existing records."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.database import DatabaseManager

def run_migration():
    db_path = PROJECT_ROOT / "data" / "database" / "retainiq.db"
    print(f"Opening database at {db_path}...")
    db = DatabaseManager(db_path=db_path)

    with db.get_connection() as conn:
        cursor = conn.cursor()

        # Check existing columns
        cursor.execute("PRAGMA table_info(customer_predictions);")
        cols = [c[1] for c in cursor.fetchall()]
        print(f"customer_predictions columns: {cols}")

        cursor.execute("PRAGMA table_info(prediction_history);")
        hcols = [c[1] for c in cursor.fetchall()]
        print(f"prediction_history columns: {hcols}")

        # Mark all existing 4,438 preloaded/test records as 'demo'
        cursor.execute("UPDATE customer_predictions SET data_source = 'demo' WHERE data_source IS NULL OR data_source = 'user';")
        cp_updated = cursor.rowcount
        cursor.execute("UPDATE prediction_history SET data_source = 'demo' WHERE data_source IS NULL OR data_source = 'user';")
        ph_updated = cursor.rowcount
        conn.commit()

        print(f"Updated {cp_updated} customer_predictions to data_source='demo'")
        print(f"Updated {ph_updated} prediction_history to data_source='demo'")

        # Verify distributions
        cursor.execute("SELECT data_source, count(*) FROM customer_predictions GROUP BY data_source;")
        print("customer_predictions by data_source:", cursor.fetchall())

        cursor.execute("SELECT data_source, count(*) FROM prediction_history GROUP BY data_source;")
        print("prediction_history by data_source:", cursor.fetchall())

        # Test querying via DatabaseManager
        user_preds = db.get_all_predictions(data_source="user")
        print(f"DatabaseManager.get_all_predictions(data_source='user'): {len(user_preds)} rows (EXPECTED: 0)")

        demo_preds = db.get_all_predictions(data_source="demo")
        print(f"DatabaseManager.get_all_predictions(data_source='demo'): {len(demo_preds)} rows (EXPECTED: 4438)")

        all_preds = db.get_all_predictions(data_source="all")
        print(f"DatabaseManager.get_all_predictions(data_source='all'): {len(all_preds)} rows (EXPECTED: 4438)")

        summary = db.get_segment_summary(data_source="user")
        print(f"DatabaseManager.get_segment_summary(data_source='user'): {len(summary)} rows (EXPECTED: 0)")

        assert len(user_preds) == 0, f"Expected 0 user predictions, got {len(user_preds)}"
        assert len(demo_preds) == 4438, f"Expected 4438 demo predictions, got {len(demo_preds)}"
        print("\nAll database migration assertions passed successfully!")

if __name__ == "__main__":
    run_migration()
