# RetainIQ – Predictive Customer Retention Engine (React + FastAPI)

RetainIQ is an enterprise-grade Machine Learning web application and predictive customer retention engine migrated to a modern **React (Vite) + FastAPI (Uvicorn)** stack, combining:
1. **Customer Lifetime Value (CLV) Prediction** (predicting future 6-month revenue via Random Forest regression)
2. **Customer Churn Risk Prediction** (calibrated churn probability via Random Forest classification)
3. **Behavioral Action Engine** (prescribing personalized, ROI-optimized retention strategies)
4. **SQLite Persistence Layer** (`data/database/retainiq.db` storing scored profiles, segments, actions, and history)
5. **High-Performance FastAPI Backend** (`backend/` with REST API on port 8000)
6. **Modern React SaaS Dashboard** (`frontend/` built with Tailwind CSS, Lucide icons, and Recharts on port 5173)

---

## 1. System Architecture

```text
MINI Project/
│
├── backend/                       # FastAPI REST API Backend (Port 8000)
│   ├── main.py                    # App entry point, CORS, lifespan model warmup
│   ├── routes/
│   │   ├── health.py              # GET /api/health
│   │   ├── dashboard.py           # GET /api/dashboard
│   │   ├── customers.py           # GET /api/customers, GET /api/customers/{id}
│   │   ├── predict.py             # POST /api/predict, POST /api/batch-predict
│   │   └── history.py             # GET /api/history
│   └── services/
│       └── engine_service.py      # Singleton orchestrating ML models & SQLite
│
├── frontend/                      # React + Vite SaaS Frontend (Port 5173)
│   ├── package.json
│   ├── vite.config.js             # Vite config with /api proxy to FastAPI
│   ├── tailwind.config.js
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx                # Layout, header, and page navigation router
│   │   ├── index.css
│   │   ├── services/
│   │   │   └── api.js             # Reusable async API client
│   │   ├── components/
│   │   │   ├── Sidebar.jsx        # Dark theme sidebar with icons
│   │   │   ├── Header.jsx         # Live status pill & title bar
│   │   │   ├── MetricCard.jsx     # Modern SaaS KPI metric cards
│   │   │   └── SegmentBadge.jsx   # Color-coded segment badges
│   │   └── pages/
│   │       ├── Dashboard.jsx      # Page 1: Executive Analytics, Donut & Bar Charts
│   │       ├── CustomerLookup.jsx # Page 2: Customer 360°, Actions & Signals
│   │       ├── CustomerSimulation.jsx # Page 3: What-If Sandbox (Read-only)
│   │       ├── BatchScoring.jsx   # Page 4: Bulk CSV Scoring & Export
│   │       └── PredictionHistory.jsx # Page 5: SQLite Audit Log & Filtering
│
├── data/
│   ├── raw/                       # Raw transactions (Online Retail.xlsx)
│   ├── processed/                 # Cleaned transactions and RFM feature matrices
│   └── database/                  # SQLite database (retainiq.db)
│
├── models/                        # Serialized ML models (.joblib)
│   ├── churn_model.joblib
│   └── clv_model.joblib
│
├── src/                           # Original ML Source Code (Preserved intact)
│   ├── churn_model.py
│   ├── clv_model.py
│   ├── action_engine.py
│   ├── database.py
│   └── integration.py
│
├── app/                           # Legacy Streamlit Web Application (Preserved)
├── tests/                         # Pytest & direct route testing suite
└── README.md
```

---

## 2. Fast Setup & Local Run Instructions

To run the complete React + FastAPI web application, open two separate terminal tabs inside the project folder:

### Terminal 1: Start FastAPI Backend (Port 8000)
```powershell
python -m uvicorn backend.main:app --port 8000 --reload
```
* **API Documentation & Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
* **API Health Endpoint:** [http://localhost:8000/api/health](http://localhost:8000/api/health)

### Terminal 2: Start React Frontend (Port 5173)
```powershell
cd frontend
npm run dev
```
* **Web Application:** [http://localhost:5173](http://localhost:5173)

---

## 3. FastAPI REST Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health status and loaded model metadata |
| `GET` | `/api/dashboard` | Portfolio summary metrics, segmentation donut, and CLV/churn distribution |
| `GET` | `/api/customers` | Paginated customer list with search & segment filters |
| `GET` | `/api/customers/{id}` | Customer 360° profile, ML scores, next-best action, and behavioral metrics |
| `POST` | `/api/predict` | Single customer What-If simulation with trained models (read-only) |
| `POST` | `/api/batch-predict` | Multipart CSV upload for bulk scoring, segment assignment, and export |
| `GET` | `/api/history` | Paginated SQLite audit trail and scoring history |

---

## 4. Automated Testing

To run the complete automated test suite (verifying models, database, and all API route logic):

```powershell
# Run ML & database unit tests
python -m pytest tests/test_action_engine.py tests/test_database.py tests/test_data_processing.py tests/test_model_inference.py tests/test_integration.py -v

# Run FastAPI API logic verification
python tests/test_api_direct.py
```
