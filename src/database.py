"""Database management module for RetainIQ.

Provides an SQLite persistence layer for customer predictions, segments,
recommended actions, and historical audits.
"""

from contextlib import contextmanager
from datetime import datetime
import logging
from pathlib import Path
import sqlite3
from typing import Dict, List, Optional, Union
import pandas as pd

logger = logging.getLogger("Database")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")

DEFAULT_DB_PATH = Path("data/database/retainiq.db")


class DatabaseManager:
    """Manages SQLite storage and retrieval for RetainIQ customer predictions."""

    def __init__(self, db_path: Optional[Union[str, Path]] = None):
        """Initialize database manager with target sqlite file."""
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    @contextmanager
    def get_connection(self):
        """Context manager that opens and automatically closes SQLite connections."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def init_db(self):
        """Initialize SQLite database tables with appropriate schemas and indexes."""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # 1. Users table for authentication
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL COLLATE NOCASE,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users (email)")

            # 2. Check customer_predictions schema and perform safe migration if needed
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='customer_predictions'")
            has_table = cursor.fetchone() is not None

            if not has_table:
                cursor.execute("""
                    CREATE TABLE customer_predictions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL DEFAULT 0,
                        customer_id TEXT NOT NULL,
                        predicted_clv REAL NOT NULL,
                        churn_probability REAL NOT NULL,
                        customer_segment TEXT NOT NULL,
                        recommended_action TEXT NOT NULL,
                        action_explanation TEXT NOT NULL,
                        recency_days REAL,
                        frequency INTEGER,
                        monetary_value REAL,
                        prediction_timestamp TEXT NOT NULL,
                        data_source TEXT NOT NULL DEFAULT 'user',
                        UNIQUE(user_id, customer_id)
                    )
                """)
            else:
                cursor.execute("PRAGMA table_info(customer_predictions)")
                cols = [row["name"] for row in cursor.fetchall()]
                if "user_id" not in cols:
                    logger.info("Migrating customer_predictions table to support multi-user isolation...")
                    cursor.execute("""
                        CREATE TABLE customer_predictions_new (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            user_id INTEGER NOT NULL DEFAULT 0,
                            customer_id TEXT NOT NULL,
                            predicted_clv REAL NOT NULL,
                            churn_probability REAL NOT NULL,
                            customer_segment TEXT NOT NULL,
                            recommended_action TEXT NOT NULL,
                            action_explanation TEXT NOT NULL,
                            recency_days REAL,
                            frequency INTEGER,
                            monetary_value REAL,
                            prediction_timestamp TEXT NOT NULL,
                            data_source TEXT NOT NULL DEFAULT 'user',
                            UNIQUE(user_id, customer_id)
                        )
                    """)
                    cursor.execute("""
                        INSERT INTO customer_predictions_new (
                            user_id, customer_id, predicted_clv, churn_probability, customer_segment,
                            recommended_action, action_explanation, recency_days, frequency,
                            monetary_value, prediction_timestamp, data_source
                        ) SELECT 0, customer_id, predicted_clv, churn_probability, customer_segment,
                            recommended_action, action_explanation, recency_days, frequency,
                            monetary_value, prediction_timestamp, data_source
                          FROM customer_predictions
                    """)
                    cursor.execute("DROP TABLE customer_predictions")
                    cursor.execute("ALTER TABLE customer_predictions_new RENAME TO customer_predictions")
                    logger.info("Successfully migrated customer_predictions to multi-user schema.")
                else:
                    cursor.execute("UPDATE customer_predictions SET user_id = 0 WHERE user_id IS NULL")

            # 3. Prediction history audit table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS prediction_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    customer_id TEXT NOT NULL,
                    predicted_clv REAL NOT NULL,
                    churn_probability REAL NOT NULL,
                    customer_segment TEXT NOT NULL,
                    recommended_action TEXT NOT NULL,
                    prediction_timestamp TEXT NOT NULL,
                    data_source TEXT NOT NULL DEFAULT 'user'
                )
            """)

            cursor.execute("PRAGMA table_info(prediction_history)")
            hist_cols = [row["name"] for row in cursor.fetchall()]
            if "user_id" not in hist_cols:
                cursor.execute("ALTER TABLE prediction_history ADD COLUMN user_id INTEGER")
                logger.info("Migrated prediction_history: added user_id column.")
            if "data_source" not in hist_cols:
                cursor.execute("ALTER TABLE prediction_history ADD COLUMN data_source TEXT NOT NULL DEFAULT 'user'")
                logger.info("Migrated prediction_history: added data_source column.")

            # Create indexes for fast, isolated queries
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_cust_hist
                ON prediction_history (customer_id, prediction_timestamp)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_pred_hist_user
                ON prediction_history (user_id)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_cust_pred_user
                ON customer_predictions (user_id)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_cust_pred_source
                ON customer_predictions (data_source)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_pred_hist_source
                ON prediction_history (data_source)
            """)
            conn.commit()
            logger.info(f"Database initialized successfully at: {self.db_path.resolve()}")

    def create_user(self, full_name: str, email: str, password_hash: str) -> Dict:
        """Create a new user account with unique email."""
        clean_email = email.strip().lower()
        clean_name = full_name.strip()
        created_at = datetime.now().isoformat()
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users (full_name, email, password_hash, created_at)
                VALUES (?, ?, ?, ?)
            """, (clean_name, clean_email, password_hash, created_at))
            user_id = cursor.lastrowid
            conn.commit()
            return {
                "id": user_id,
                "full_name": clean_name,
                "email": clean_email,
                "created_at": created_at
            }

    def get_user_by_email(self, email: str) -> Optional[Dict]:
        """Fetch a user record by email (case-insensitive)."""
        clean_email = email.strip().lower()
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE LOWER(email) = ?", (clean_email,))
            row = cursor.fetchone()
            if row:
                return dict(row)
        return None

    def get_user_by_id(self, user_id: int) -> Optional[Dict]:
        """Fetch a user record by ID (excludes password_hash for security)."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, full_name, email, created_at FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            if row:
                return dict(row)
        return None

    def save_prediction(
        self,
        customer_id: str,
        predicted_clv: float,
        churn_probability: float,
        customer_segment: str,
        recommended_action: str,
        action_explanation: str,
        recency_days: Optional[float] = None,
        frequency: Optional[int] = None,
        monetary_value: Optional[float] = None,
        timestamp: Optional[str] = None,
        data_source: str = "user",
        user_id: Optional[int] = None
    ) -> bool:
        """Save or update a single customer prediction record associated with a user."""
        ts = timestamp or datetime.now().isoformat()
        clean_cid = str(customer_id).strip()
        uid = int(user_id) if user_id is not None else 0

        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Upsert into latest predictions table (avoids duplicates per user and customer_id)
            cursor.execute("""
                INSERT INTO customer_predictions (
                    user_id, customer_id, predicted_clv, churn_probability, customer_segment,
                    recommended_action, action_explanation, recency_days, frequency,
                    monetary_value, prediction_timestamp, data_source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id, customer_id) DO UPDATE SET
                    predicted_clv = excluded.predicted_clv,
                    churn_probability = excluded.churn_probability,
                    customer_segment = excluded.customer_segment,
                    recommended_action = excluded.recommended_action,
                    action_explanation = excluded.action_explanation,
                    recency_days = excluded.recency_days,
                    frequency = excluded.frequency,
                    monetary_value = excluded.monetary_value,
                    prediction_timestamp = excluded.prediction_timestamp,
                    data_source = excluded.data_source
            """, (
                uid, clean_cid, float(predicted_clv), float(churn_probability),
                customer_segment, recommended_action, action_explanation,
                recency_days, frequency, monetary_value, ts, data_source
            ))

            # Append to history table for audit logging
            cursor.execute("""
                INSERT INTO prediction_history (
                    user_id, customer_id, predicted_clv, churn_probability, customer_segment,
                    recommended_action, prediction_timestamp, data_source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                uid, clean_cid, float(predicted_clv), float(churn_probability),
                customer_segment, recommended_action, ts, data_source
            ))

            conn.commit()
            return True

    def save_batch_predictions(
        self,
        df: pd.DataFrame,
        data_source: str = "user",
        user_id: Optional[int] = None
    ) -> int:
        """Save a batch DataFrame of customer predictions efficiently for an authenticated user.

        Expected columns in df:
            customer_id, predicted_clv, churn_probability, customer_segment,
            recommended_action, action_explanation, (optional: recency_days, frequency, monetary_value, data_source)
        """
        if df.empty:
            return 0

        ts = datetime.now().isoformat()
        records_to_insert = []
        history_records = []

        for _, row in df.iterrows():
            cid = str(row["customer_id"]).strip()
            clv = float(row["predicted_clv"])
            churn = float(row["churn_probability"])
            seg = str(row["customer_segment"])
            act = str(row["recommended_action"])
            exp = str(row.get("action_explanation", ""))
            rec = float(row.get("recency_days", 0.0)) if pd.notnull(row.get("recency_days")) else None
            freq = int(row.get("frequency", 0)) if pd.notnull(row.get("frequency")) else None
            mon = float(row.get("monetary_value", 0.0)) if pd.notnull(row.get("monetary_value")) else None
            src = str(row.get("data_source", data_source))
            uid = int(user_id) if user_id is not None else (int(row.get("user_id")) if pd.notnull(row.get("user_id")) and row.get("user_id") is not None else 0)

            records_to_insert.append((uid, cid, clv, churn, seg, act, exp, rec, freq, mon, ts, src))
            history_records.append((uid, cid, clv, churn, seg, act, ts, src))

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.executemany("""
                INSERT INTO customer_predictions (
                    user_id, customer_id, predicted_clv, churn_probability, customer_segment,
                    recommended_action, action_explanation, recency_days, frequency,
                    monetary_value, prediction_timestamp, data_source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id, customer_id) DO UPDATE SET
                    predicted_clv = excluded.predicted_clv,
                    churn_probability = excluded.churn_probability,
                    customer_segment = excluded.customer_segment,
                    recommended_action = excluded.recommended_action,
                    action_explanation = excluded.action_explanation,
                    recency_days = excluded.recency_days,
                    frequency = excluded.frequency,
                    monetary_value = excluded.monetary_value,
                    prediction_timestamp = excluded.prediction_timestamp,
                    data_source = excluded.data_source
            """, records_to_insert)

            cursor.executemany("""
                INSERT INTO prediction_history (
                    user_id, customer_id, predicted_clv, churn_probability, customer_segment,
                    recommended_action, prediction_timestamp, data_source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, history_records)

            conn.commit()
            logger.info(f"Saved batch of {len(records_to_insert)} customer predictions to database for user {user_id}.")
            return len(records_to_insert)

    def get_customer_prediction(
        self,
        customer_id: str,
        user_id: Optional[int] = None,
        data_source: Optional[str] = None
    ) -> Optional[Dict]:
        """Fetch the latest prediction and action for a single customer strictly isolated by user."""
        clean_cid = str(customer_id).strip()
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if user_id is not None:
                cursor.execute(
                    "SELECT * FROM customer_predictions WHERE customer_id = ? AND user_id = ?",
                    (clean_cid, int(user_id))
                )
            elif data_source and data_source != "all":
                cursor.execute(
                    "SELECT * FROM customer_predictions WHERE customer_id = ? AND data_source = ?",
                    (clean_cid, data_source)
                )
            else:
                cursor.execute(
                    "SELECT * FROM customer_predictions WHERE customer_id = ? ORDER BY CASE WHEN user_id > 0 THEN 0 ELSE 1 END LIMIT 1",
                    (clean_cid,)
                )
            row = cursor.fetchone()
            if row:
                return dict(row)
        return None

    def get_all_predictions(
        self,
        user_id: Optional[int] = None,
        data_source: Optional[str] = "user"
    ) -> pd.DataFrame:
        """Fetch customer predictions strictly isolated by user_id."""
        with self.get_connection() as conn:
            if user_id is not None:
                query = "SELECT * FROM customer_predictions WHERE user_id = ? AND data_source = ? ORDER BY predicted_clv DESC"
                df = pd.read_sql_query(query, conn, params=(int(user_id), data_source or "user"))
            elif data_source == "demo":
                query = "SELECT * FROM customer_predictions WHERE data_source = 'demo' ORDER BY predicted_clv DESC"
                df = pd.read_sql_query(query, conn)
            else:
                query = "SELECT * FROM customer_predictions WHERE (user_id IS NULL OR user_id = 0) AND data_source = ? ORDER BY predicted_clv DESC"
                df = pd.read_sql_query(query, conn, params=(data_source or "user",))
            return df

    def get_prediction_history(
        self,
        customer_id: Optional[str] = None,
        user_id: Optional[int] = None,
        data_source: Optional[str] = "user"
    ) -> pd.DataFrame:
        """Fetch historical predictions log strictly isolated by user_id."""
        with self.get_connection() as conn:
            where_clauses = []
            params = []

            if user_id is not None:
                where_clauses.append("user_id = ?")
                params.append(int(user_id))
                if data_source and data_source != "all":
                    where_clauses.append("data_source = ?")
                    params.append(data_source)
            elif data_source == "demo":
                where_clauses.append("data_source = 'demo'")
            else:
                where_clauses.append("(user_id IS NULL OR user_id = 0)")
                if data_source and data_source != "all":
                    where_clauses.append("data_source = ?")
                    params.append(data_source)

            if customer_id:
                clean_cid = str(customer_id).strip()
                where_clauses.append("customer_id LIKE ?")
                params.append(f"%{clean_cid}%")

            where_sql = " WHERE " + " AND ".join(where_clauses)
            query = f"SELECT * FROM prediction_history {where_sql} ORDER BY prediction_timestamp DESC"
            return pd.read_sql_query(query, conn, params=params)

    def get_segment_summary(
        self,
        user_id: Optional[int] = None,
        data_source: Optional[str] = "user"
    ) -> pd.DataFrame:
        """Return aggregated summary counts and average values per segment strictly isolated by user."""
        with self.get_connection() as conn:
            if user_id is not None:
                query = """
                    SELECT
                        customer_segment,
                        COUNT(*) as total_customers,
                        ROUND(AVG(churn_probability), 3) as avg_churn_risk,
                        ROUND(AVG(predicted_clv), 2) as avg_predicted_clv,
                        ROUND(SUM(predicted_clv), 2) as total_predicted_clv
                    FROM customer_predictions
                    WHERE user_id = ? AND data_source = ?
                    GROUP BY customer_segment
                    ORDER BY total_predicted_clv DESC
                """
                return pd.read_sql_query(query, conn, params=(int(user_id), data_source or "user"))
            elif data_source == "demo":
                query = """
                    SELECT
                        customer_segment,
                        COUNT(*) as total_customers,
                        ROUND(AVG(churn_probability), 3) as avg_churn_risk,
                        ROUND(AVG(predicted_clv), 2) as avg_predicted_clv,
                        ROUND(SUM(predicted_clv), 2) as total_predicted_clv
                    FROM customer_predictions
                    WHERE data_source = 'demo'
                    GROUP BY customer_segment
                    ORDER BY total_predicted_clv DESC
                """
                return pd.read_sql_query(query, conn)
            else:
                query = """
                    SELECT
                        customer_segment,
                        COUNT(*) as total_customers,
                        ROUND(AVG(churn_probability), 3) as avg_churn_risk,
                        ROUND(AVG(predicted_clv), 2) as avg_predicted_clv,
                        ROUND(SUM(predicted_clv), 2) as total_predicted_clv
                    FROM customer_predictions
                    WHERE (user_id IS NULL OR user_id = 0) AND data_source = ?
                    GROUP BY customer_segment
                    ORDER BY total_predicted_clv DESC
                """
                return pd.read_sql_query(query, conn, params=(data_source or "user",))
