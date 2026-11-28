import pytest
import sqlite3
from fastapi import HTTPException
from backend.routes.auth import signup, login, get_me, logout, SignupRequest, LoginRequest
from backend.routes.dashboard import get_dashboard_data
from backend.routes.customers import list_customers, get_customer_detail
from backend.routes.predict import predict_single, PredictRequest
from backend.services.engine_service import get_engine_service
from backend.services.auth_service import hash_password, verify_password, create_access_token, decode_access_token


@pytest.fixture(autouse=True)
def clean_test_users():
    srv = get_engine_service()
    with srv.db_manager.get_connection() as conn:
        conn.execute("DELETE FROM users WHERE email IN ('test_alice@retainiq.io', 'test_bob@retainiq.io')")
        conn.execute("DELETE FROM customer_predictions WHERE customer_id LIKE 'TEST_ISO_%'")
        conn.execute("DELETE FROM prediction_history WHERE customer_id LIKE 'TEST_ISO_%'")
        conn.commit()
    yield
    with srv.db_manager.get_connection() as conn:
        conn.execute("DELETE FROM users WHERE email IN ('test_alice@retainiq.io', 'test_bob@retainiq.io')")
        conn.execute("DELETE FROM customer_predictions WHERE customer_id LIKE 'TEST_ISO_%'")
        conn.execute("DELETE FROM prediction_history WHERE customer_id LIKE 'TEST_ISO_%'")
        conn.commit()


def test_password_hashing_security():
    password = "SuperSecretPassword123!"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("WrongPassword!", hashed) is False


def test_jwt_token_generation_and_validation():
    token = create_access_token(user_id=42, email="analyst@retainiq.io", full_name="Analyst User")
    payload = decode_access_token(token)
    assert payload["sub"] == "42"
    assert payload["email"] == "analyst@retainiq.io"
    assert payload["full_name"] == "Analyst User"


def test_new_user_signup_and_duplicate_rejection():
    # 1. Valid signup
    res = signup(SignupRequest(
        full_name="Alice Analyst",
        email="test_alice@retainiq.io",
        password="SecurePassword123!",
        confirm_password="SecurePassword123!"
    ))
    assert "access_token" in res
    assert res["user"]["email"] == "test_alice@retainiq.io"

    # 2. Duplicate rejection
    with pytest.raises(HTTPException) as exc_info:
        signup(SignupRequest(
            full_name="Alice Duplicate",
            email="test_alice@retainiq.io",
            password="SecurePassword123!",
            confirm_password="SecurePassword123!"
        ))
    assert exc_info.value.status_code == 400


def test_login_success_and_invalid_credentials():
    # Setup user
    signup(SignupRequest(
        full_name="Alice Analyst",
        email="test_alice@retainiq.io",
        password="SecurePassword123!",
        confirm_password="SecurePassword123!"
    ))

    # Correct login
    login_res = login(LoginRequest(email="test_alice@retainiq.io", password="SecurePassword123!"))
    assert "access_token" in login_res

    # Incorrect password
    with pytest.raises(HTTPException) as exc_info:
        login(LoginRequest(email="test_alice@retainiq.io", password="IncorrectPassword!"))
    assert exc_info.value.status_code == 401


def test_multi_user_data_isolation():
    srv = get_engine_service()

    # User 1: Alice
    u1 = signup(SignupRequest(
        full_name="Alice Analyst",
        email="test_alice@retainiq.io",
        password="SecurePassword123!",
        confirm_password="SecurePassword123!"
    ))["user"]

    # User 2: Bob
    u2 = signup(SignupRequest(
        full_name="Bob Manager",
        email="test_bob@retainiq.io",
        password="SecurePassword456!",
        confirm_password="SecurePassword456!"
    ))["user"]

    # Both dashboards start at 0
    dash_u1 = get_dashboard_data(data_source="user", current_user=u1)
    dash_u2 = get_dashboard_data(data_source="user", current_user=u2)
    assert dash_u1["summary"]["total_customers"] == 0
    assert dash_u2["summary"]["total_customers"] == 0

    # Alice saves a customer
    srv.db_manager.save_prediction(
        customer_id="TEST_ISO_CUST_1",
        predicted_clv=4500.0,
        churn_probability=0.10,
        customer_segment="Champions",
        recommended_action="VIP Concierge",
        action_explanation="High value customer",
        user_id=u1["id"]
    )

    # Alice sees 1 customer
    dash_u1_after = get_dashboard_data(data_source="user", current_user=u1)
    assert dash_u1_after["summary"]["total_customers"] == 1

    # Bob STILL sees 0 customers
    dash_u2_after = get_dashboard_data(data_source="user", current_user=u2)
    assert dash_u2_after["summary"]["total_customers"] == 0

    # Bob querying Alice's customer gets 404
    with pytest.raises(HTTPException) as exc_info:
        get_customer_detail(customer_id="TEST_ISO_CUST_1", current_user=u2)
    assert exc_info.value.status_code == 404

    # Alice querying her customer succeeds
    alice_cust = get_customer_detail(customer_id="TEST_ISO_CUST_1", current_user=u1)
    assert alice_cust["customer_id"] == "TEST_ISO_CUST_1"


def test_legacy_demo_records_intact():
    srv = get_engine_service()
    with srv.db_manager.get_connection() as conn:
        demo_cnt = conn.execute("SELECT count(*) FROM customer_predictions WHERE data_source = 'demo'").fetchone()[0]
        assert demo_cnt == 4438
