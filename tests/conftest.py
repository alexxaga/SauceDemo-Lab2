from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument('--window-size=1440,1000')
    options.add_argument('--disable-features=PasswordLeakDetection')
    options.add_experimental_option('prefs', {
        'credentials_enable_service': False,
        'profile.password_manager_enabled': False,
        'profile.password_manager_leak_detection': False,
    })
    browser = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()), options=options
    )
    try:
        yield browser
    finally:
        browser.quit()
