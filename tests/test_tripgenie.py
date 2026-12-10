"""Selenium test suite for TripGenie (headless Chrome). 20 test cases."""
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from conftest import BASE_URL, PASSWORD, login, signup, unique_email


def alert_text(wait):
    return wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".alert-error"))).text


# ---------- Page load / UI ----------

def test_01_login_page_loads(driver, wait):
    driver.get(f"{BASE_URL}/login")
    heading = wait.until(EC.visibility_of_element_located((By.TAG_NAME, "h1")))
    assert heading.text == "Welcome back"


def test_02_login_form_has_fields(driver, wait):
    driver.get(f"{BASE_URL}/login")
    email = wait.until(EC.visibility_of_element_located((By.ID, "login-email")))
    pwd = driver.find_element(By.ID, "login-password")
    btn = driver.find_element(By.ID, "login-submit-btn")
    assert email.get_attribute("type") == "email"
    assert pwd.get_attribute("type") == "password"
    assert btn.text == "Sign In"


def test_03_signup_page_loads(driver, wait):
    driver.get(f"{BASE_URL}/signup")
    heading = wait.until(EC.visibility_of_element_located((By.TAG_NAME, "h1")))
    assert heading.text == "Create your account"
    for field in ["signup-name", "signup-email", "signup-password", "signup-confirm"]:
        assert driver.find_element(By.ID, field).is_displayed()


def test_04_login_to_signup_link(driver, wait):
    driver.get(f"{BASE_URL}/login")
    wait.until(EC.element_to_be_clickable((By.LINK_TEXT, "Create one"))).click()
    wait.until(EC.url_contains("/signup"))
    assert driver.current_url.endswith("/signup")


def test_05_signup_to_login_link(driver, wait):
    driver.get(f"{BASE_URL}/signup")
    wait.until(EC.element_to_be_clickable((By.LINK_TEXT, "Sign in"))).click()
    wait.until(EC.url_contains("/login"))
    assert driver.current_url.endswith("/login")


# ---------- Route protection ----------

def test_06_home_redirects_to_login_when_logged_out(driver, wait):
    driver.get(f"{BASE_URL}/")
    wait.until(EC.url_contains("/login"))
    assert "/login" in driver.current_url


def test_07_dashboard_redirects_to_login_when_logged_out(driver, wait):
    driver.get(f"{BASE_URL}/dashboard")
    wait.until(EC.url_contains("/login"))
    assert "/login" in driver.current_url


def test_08_unknown_route_redirects_to_login(driver, wait):
    driver.get(f"{BASE_URL}/this-page-does-not-exist")
    wait.until(EC.url_contains("/login"))
    assert "/login" in driver.current_url


# ---------- Client-side validation ----------

def test_09_empty_login_blocked_by_browser_validation(driver, wait):
    driver.get(f"{BASE_URL}/login")
    wait.until(EC.element_to_be_clickable((By.ID, "login-submit-btn"))).click()
    email = driver.find_element(By.ID, "login-email")
    assert driver.execute_script("return arguments[0].validity.valueMissing;", email)
    assert "/login" in driver.current_url


def test_10_invalid_email_format_blocked(driver, wait):
    driver.get(f"{BASE_URL}/login")
    wait.until(EC.visibility_of_element_located((By.ID, "login-email"))).send_keys("not-an-email")
    driver.find_element(By.ID, "login-password").send_keys("whatever")
    driver.find_element(By.ID, "login-submit-btn").click()
    email = driver.find_element(By.ID, "login-email")
    assert driver.execute_script("return arguments[0].validity.typeMismatch;", email)


def test_11_signup_password_mismatch(driver, wait):
    signup(driver, "Mismatch User", unique_email(), PASSWORD, confirm="Different999")
    assert alert_text(wait) == "Passwords do not match."


# ---------- Signup (writes to PostgreSQL) ----------

def test_12_signup_success_creates_user(driver, wait):
    signup(driver, "New Selenium User", unique_email(), PASSWORD)
    wait.until(EC.url_to_be(f"{BASE_URL}/"))
    nav = wait.until(EC.visibility_of_element_located((By.TAG_NAME, "nav")))
    assert "New Selenium User" in nav.text


def test_13_signup_duplicate_email_rejected(driver, wait, registered_user):
    signup(driver, "Duplicate", registered_user["email"], PASSWORD)
    assert alert_text(wait) == "User already exists"


def test_14_signup_short_password_rejected_by_backend(driver, wait):
    signup(driver, "Short Pwd", unique_email(), "123")
    assert alert_text(wait) == "Signup failed. Please try again."
    assert "/signup" in driver.current_url


# ---------- Login (reads from PostgreSQL) ----------

def test_15_login_success(driver, wait, registered_user):
    login(driver, registered_user["email"], registered_user["password"])
    wait.until(EC.url_to_be(f"{BASE_URL}/"))
    token = driver.execute_script("return localStorage.getItem('tg_token');")
    assert token


def test_16_login_wrong_password(driver, wait, registered_user):
    login(driver, registered_user["email"], "WrongPassword!")
    assert alert_text(wait) == "Invalid password"


def test_17_login_unknown_user(driver, wait):
    login(driver, unique_email(), PASSWORD)
    assert alert_text(wait) == "User not found"


# ---------- Authenticated pages ----------

def test_18_home_page_has_trip_form(driver, wait, registered_user):
    login(driver, registered_user["email"], registered_user["password"])
    wait.until(EC.url_to_be(f"{BASE_URL}/"))
    box = wait.until(EC.visibility_of_element_located((By.ID, "trip-description")))
    btn = driver.find_element(By.ID, "plan-trip-btn")
    assert not btn.is_enabled()          # disabled while description is empty
    box.send_keys("5 day trip to Lahore for 2 people")
    assert btn.is_enabled()


def test_19_dashboard_shows_my_trips(driver, wait, registered_user):
    login(driver, registered_user["email"], registered_user["password"])
    wait.until(EC.url_to_be(f"{BASE_URL}/"))
    wait.until(EC.element_to_be_clickable((By.LINK_TEXT, "My Trips"))).click()
    wait.until(EC.url_contains("/dashboard"))
    heading = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "h1.page-title")))
    assert heading.text == "My Trips"
    # New user has no trips saved in the DB -> empty state
    empty = wait.until(EC.visibility_of_element_located((By.ID, "start-planning-btn")))
    assert empty.is_displayed()


def test_20_logout_clears_session(driver, wait, registered_user):
    login(driver, registered_user["email"], registered_user["password"])
    wait.until(EC.url_to_be(f"{BASE_URL}/"))
    wait.until(EC.element_to_be_clickable((By.XPATH, "//nav//button[text()='Sign Out']"))).click()
    wait.until(EC.url_contains("/login"))
    assert driver.execute_script("return localStorage.getItem('tg_token');") is None
    driver.get(f"{BASE_URL}/dashboard")          # protected page is blocked again
    wait.until(EC.url_contains("/login"))
