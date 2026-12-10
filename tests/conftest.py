import os
import uuid

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.environ.get("BASE_URL", "http://localhost:4000").rstrip("/")
PASSWORD = "Secret123"


def make_driver():
    opts = webdriver.ChromeOptions()
    opts.binary_location = os.environ.get("CHROME_BIN", "/usr/bin/chromium")
    opts.add_argument("--headless=new")          # required: no display on EC2
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--window-size=1920,1080")  # desktop layout so navbar is visible
    service = Service(os.environ.get("CHROMEDRIVER_PATH", "/usr/bin/chromedriver"))
    driver = webdriver.Chrome(service=service, options=opts)
    driver.set_page_load_timeout(60)
    return driver


@pytest.fixture
def driver():
    d = make_driver()
    yield d
    d.quit()


@pytest.fixture
def base_url():
    return BASE_URL


@pytest.fixture
def wait(driver):
    return WebDriverWait(driver, 20)


def unique_email():
    return f"selenium_{uuid.uuid4().hex[:10]}@test.com"


def signup(driver, name, email, password, confirm=None):
    driver.get(f"{BASE_URL}/signup")
    w = WebDriverWait(driver, 20)
    w.until(EC.visibility_of_element_located((By.ID, "signup-name"))).send_keys(name)
    driver.find_element(By.ID, "signup-email").send_keys(email)
    driver.find_element(By.ID, "signup-password").send_keys(password)
    driver.find_element(By.ID, "signup-confirm").send_keys(confirm if confirm is not None else password)
    driver.find_element(By.ID, "signup-submit-btn").click()


def login(driver, email, password):
    driver.get(f"{BASE_URL}/login")
    w = WebDriverWait(driver, 20)
    w.until(EC.visibility_of_element_located((By.ID, "login-email"))).send_keys(email)
    driver.find_element(By.ID, "login-password").send_keys(password)
    driver.find_element(By.ID, "login-submit-btn").click()


@pytest.fixture(scope="session")
def registered_user():
    """Creates one real user in PostgreSQL (through the UI) for login tests."""
    d = make_driver()
    try:
        user = {"name": "Selenium Tester", "email": unique_email(), "password": PASSWORD}
        signup(d, user["name"], user["email"], user["password"])
        WebDriverWait(d, 20).until(EC.url_to_be(f"{BASE_URL}/"))
        return user
    finally:
        d.quit()
