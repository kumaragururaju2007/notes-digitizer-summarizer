import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.database import SessionLocal
from app.database.models import User, Note, Flashcard
from app.auth.security import hash_password

client = TestClient(app)

def test_auth_register_and_login_flow():
    test_email = "test_auth_student@notewise.ai"
    test_password = "Password123"

    # Clean up test user if exists
    db = SessionLocal()
    existing = db.query(User).filter(User.email == test_email).first()
    if existing:
        db.delete(existing)
        db.commit()
    db.close()

    # 1. Register User
    reg_response = client.post("/api/auth/register", json={
        "name": "Test Auth Student",
        "email": test_email,
        "password": test_password,
        "confirm_password": test_password,
        "college": "MIT Tech",
        "student_id": "STU12345"
    })
    assert reg_response.status_code == 200
    reg_data = reg_response.json()
    assert reg_data["authenticated"] is True
    assert reg_data["user"]["email"] == test_email
    assert reg_data["token"] is not None

    token = reg_data["token"]

    # 2. Duplicate Register Prevention
    dup_response = client.post("/api/auth/register", json={
        "name": "Test Auth Student",
        "email": test_email,
        "password": test_password,
        "confirm_password": test_password
    })
    assert dup_response.status_code == 400
    assert "already exists" in dup_response.json()["detail"].lower()

    # 3. Test Invalid Login
    invalid_login = client.post("/api/auth/login", json={
        "email": test_email,
        "password": "WrongPassword999"
    })
    assert invalid_login.status_code == 401

    # 4. Test Valid Login
    valid_login = client.post("/api/auth/login", json={
        "email": test_email,
        "password": test_password,
        "remember_me": True
    })
    assert valid_login.status_code == 200
    login_data = valid_login.json()
    assert login_data["authenticated"] is True
    assert login_data["user"]["email"] == test_email

    # 5. Test /api/auth/me Endpoint
    me_response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_response.status_code == 200
    me_data = me_response.json()
    assert me_data["user"]["email"] == test_email

    # 6. Test Logout
    logout_response = client.post("/api/auth/logout")
    assert logout_response.status_code == 200

def test_auth_forgot_and_reset_password():
    test_email = "recovery_student@notewise.ai"
    old_pwd = "OldPassword1"
    new_pwd = "NewPassword2"

    # Ensure user exists
    db = SessionLocal()
    existing = db.query(User).filter(User.email == test_email).first()
    if not existing:
        u = User(
            name="Recovery Student",
            email=test_email,
            password_hash=hash_password(old_pwd)
        )
        db.add(u)
        db.commit()
    db.close()

    # 1. Forgot password request (generic security response)
    forgot_resp = client.post("/api/auth/forgot-password", json={"email": test_email})
    assert forgot_resp.status_code == 200
    forgot_data = forgot_resp.json()
    assert "instructions to reset your password have been sent" in forgot_data["message"]
    reset_token = forgot_data.get("reset_token")
    assert reset_token is not None

    # 2. Reset password
    reset_resp = client.post("/api/auth/reset-password", json={
        "token": reset_token,
        "new_password": new_pwd,
        "confirm_password": new_pwd
    })
    assert reset_resp.status_code == 200

    # 3. Login with new password
    new_login = client.post("/api/auth/login", json={
        "email": test_email,
        "password": new_pwd
    })
    assert new_login.status_code == 200
    assert new_login.json()["authenticated"] is True
