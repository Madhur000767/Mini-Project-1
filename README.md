# RetainIQ – Predictive Customer Retention Engine

**Construction of an Enterprise Business Management Analysis Framework Using Artificial Intelligence**

RetainIQ is an enterprise-grade Machine Learning application built using **React (Vite) + FastAPI (Uvicorn)**. It helps businesses predict customer churn, estimate future customer value, and recommend personalized retention strategies.

## Key Features

1. **Customer Lifetime Value (CLV) Prediction** – Predicts future six-month customer revenue using a trained Random Forest regression model.
2. **Customer Churn Risk Prediction** – Estimates customer churn probability using a trained classification model.
3. **Behavioral Action Engine** – Recommends personalized retention strategies based on customer behavior and predicted risk.
4. **SQLite Persistence Layer** – Stores customer profiles, segments, actions, and prediction history.
5. **FastAPI Backend** – Provides REST APIs for predictions, customer data, dashboards, and history.
6. **React Dashboard** – Provides an interactive interface with analytics, customer insights, and batch scoring.

---

## 1. System Architecture

```text
MINI Project/
│
├── backend/
│   ├── main.py
│   ├── routes/
│   │   ├── health.py
│   │   ├── dashboard.py
│   │   ├── customers.py
│   │   ├── predict.py
│   │   ├── history.py
│   │   ├── auth.py
│   │   └── groq_ai.py
│   └── services/
│       ├── auth_service.py
│       ├── data_normalizer.py
│       ├── engine_service.py
│       └── groq_service.py
│
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── App.jsx
│       ├── main.jsx
│       ├── components/
│       ├── context/
│       ├── pages/
│       └── services/
│
├── models/
│   └── .gitkeep
│
├── src/
│   ├── churn_model.py
│   ├── clv_model.py
│   ├── action_engine.py
│   ├── database.py
│   └── integration.py
│
├── data/                 # Local data and database (not committed)
├── app/                  # Legacy Streamlit application
├── scripts/
├── tests/
├── requirements.txt
└── README.md
```

## 2. Technologies Used

| Component | Technology |
|---|---|
| Frontend | React.js, Vite |
| Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| Machine Learning | Scikit-learn |
| Data Processing | Pandas, NumPy |
| Database | SQLite |
| AI Integration | Groq API |
| Testing | Pytest |
| Version Control | Git and GitHub |

## 3. Local Setup and Run Instructions

### Prerequisites

- Python installed
- Node.js and npm installed
- Git installed

### Step 1: Clone the repository

```bash
git clone https://github.com/Madhur000767/Mini-Project-1.git
cd Mini-Project-1
```

### Step 2: Install Python dependencies

```powershell
py -m pip install -r requirements.txt
```

### Step 3: Configure environment variables

Create a `.env` file in the project root and configure:

```env
GROQ_API_KEY=your_groq_api_key
JWT_SECRET_KEY=your_secure_random_secret
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440
```

Never upload your actual `.env` file or API keys to GitHub.

### Step 4: Start the FastAPI backend

Open the first terminal in the project root:

```powershell
py -m uvicorn backend.main:app --port 8000 --reload
```

Backend API documentation:

- Swagger UI: http://localhost:8000/docs
- Health Check: http://localhost:8000/api/health

### Step 5: Start the React frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend URL:

http://localhost:5173

## 4. FastAPI REST Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Backend and model health status |
| GET | `/api/dashboard` | Dashboard summary and analytics |
| GET | `/api/customers` | Customer listing and filtering |
| GET | `/api/customers/{id}` | Individual customer profile |
| POST | `/api/predict` | Customer prediction and simulation |
| POST | `/api/batch-predict` | Bulk customer CSV scoring |
| GET | `/api/history` | Prediction history |
 
Authentication and AI-related endpoints are also available through the backend routes.

## 5. Automated Testing

Run the tests from the project root:

```powershell
py -m pytest -v
```

For individual test modules:

```powershell
py -m pytest tests/test_action_engine.py tests/test_database.py tests/test_data_processing.py tests/test_model_inference.py tests/test_integration.py -v
```

## 6. Important Notes

- Trained model files (`.joblib`), customer datasets, SQLite databases, and environment secrets are excluded from Git commits.
- The trained model artifacts and required data must be configured separately when setting up the application on another machine or deploying it.
- A valid Groq API key is required for Groq-powered AI features.
- The application currently supports local development using separate React and FastAPI servers.

## 7. Project Repository

GitHub: https://github.com/Madhur000767/Mini-Project-1

---

**RetainIQ – Turning Customer Data into Predictive Insights and Smarter Retention Decisions.**