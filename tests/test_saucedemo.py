from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse

from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException

BASE_URL = 'https://www.saucedemo.com/'
USERNAME = (By.ID, 'user-name')
PASSWORD = (By.NAME, 'password')
LOGIN = (By.CSS_SELECTOR, '.btn_action')
TITLE = (By.CSS_SELECTOR, '.title')
ITEMS = (By.CSS_SELECTOR, '.inventory_item')
NAME = (By.CSS_SELECTOR, '.inventory_item_name')
PRICE = (By.CSS_SELECTOR, '.inventory_item_price')
ADD = (By.CSS_SELECTOR, 'button.btn_inventory')
CART = (By.CSS_SELECTOR, '.shopping_cart_link')
SORT = (By.CSS_SELECTOR, '.product_sort_container')
TWITTER = (By.CSS_SELECTOR, "a[href*='twitter.com'], a[href*='x.com/']")
ERROR = (By.CSS_SELECTOR, '[data-test="error"]')
BACKPACK = 'Sauce Labs Backpack'
SCREENSHOTS = Path(__file__).resolve().parents[1] / 'screenshots'


def wait(driver, seconds=15):
    return WebDriverWait(driver, seconds, ignored_exceptions=(StaleElementReferenceException,))


def login(driver, username='standard_user', password='secret_sauce', expect_success=True):
    if not driver.find_elements(*USERNAME):
        driver.get(BASE_URL)
    user_field = wait(driver).until(EC.visibility_of_element_located(USERNAME))
    pass_field = wait(driver).until(EC.visibility_of_element_located(PASSWORD))
    user_field.clear()
    user_field.send_keys(username)
    pass_field.clear()
    pass_field.send_keys(password)
    assert user_field.get_attribute('value') == username
    assert pass_field.get_attribute('value') == password
    wait(driver).until(EC.element_to_be_clickable(LOGIN)).click()
    if expect_success:
        wait(driver).until(EC.url_contains('inventory.html'))
        assert wait(driver).until(EC.visibility_of_element_located(TITLE)).text == 'Products'


def cards(driver):
    return wait(driver).until(EC.visibility_of_all_elements_located(ITEMS))


def add_backpack(driver):
    for card in cards(driver):
        if card.find_element(*NAME).text == BACKPACK:
            card.find_element(*ADD).click()
            return
    raise AssertionError(f'Товар {BACKPACK} не найден')


def prices(driver):
    return [Decimal(element.text.replace('$', '').strip())
            for element in driver.find_elements(*PRICE)]


def test_01_login(driver):
    login(driver)


def test_02_products_and_cart(driver):
    login(driver)
    products = cards(driver)
    assert len(products) >= 3
    for card in products[:3]:
        print(f'{card.find_element(*NAME).text}: {card.find_element(*PRICE).text}')
    add_backpack(driver)
    assert wait(driver).until(EC.visibility_of_element_located(
        (By.CSS_SELECTOR, '.shopping_cart_badge'))).text == '1'

    wait(driver).until(EC.element_to_be_clickable(CART)).click()
    wait(driver).until(EC.url_contains('cart.html'))
    names = wait(driver).until(EC.visibility_of_all_elements_located(
        (By.CSS_SELECTOR, '.cart_item .inventory_item_name')))
    assert [element.text for element in names] == [BACKPACK]


def test_03_sort_prices(driver):
    login(driver)
    cards(driver)
    original = prices(driver)
    assert original
    Select(wait(driver).until(EC.element_to_be_clickable(SORT))).select_by_value('hilo')
    expected = sorted(original, reverse=True)
    wait(driver).until(lambda d: prices(d) == expected)
    assert prices(driver)[0] == max(original)


def test_04_actions(driver):
    login(driver)
    card = cards(driver)[0]
    image = card.find_element(By.CSS_SELECTOR, '.inventory_item_img img')
    button = card.find_element(*ADD)
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", card)
    driver.execute_script('''
        const image = arguments[0], button = arguments[1];
        image.addEventListener('mouseover', () => {
            image.setAttribute('data-hovered', 'true');
        });
        // Observe an actual right-button event in the capture phase.
        document.addEventListener('pointerdown', event => {
            if (event.button === 2 && button.contains(event.target)) {
                button.setAttribute('data-right-clicked', 'true');
            }
        }, true);
        document.addEventListener('contextmenu', event => {
            if (button.contains(event.target)) event.preventDefault();
        }, true);
    ''', image, button)
    ActionChains(driver).move_to_element(image).perform()
    wait(driver).until(lambda d: image.get_attribute('data-hovered') == 'true')
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
    ActionChains(driver).context_click(button).perform()
    wait(driver).until(lambda d: button.get_attribute('data-right-clicked') == 'true')


def test_05_tabs(driver):
    login(driver)
    original = driver.current_window_handle
    before = set(driver.window_handles)
    link = wait(driver).until(EC.presence_of_element_located(TWITTER))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", link)
    wait(driver).until(EC.element_to_be_clickable(link)).click()
    try:
        wait(driver, 30).until(EC.new_window_is_opened(list(before)))
        new_handle = (set(driver.window_handles) - before).pop()
        driver.switch_to.window(new_handle)

        def correct_domain(browser):
            host = urlparse(browser.current_url).hostname or ''
            return any(host == domain or host.endswith('.' + domain)
                       for domain in ('twitter.com', 'x.com'))

        assert wait(driver, 30).until(correct_domain)
    finally:
        for handle in set(driver.window_handles) - before:
            driver.switch_to.window(handle)
            driver.close()
        driver.switch_to.window(original)


def test_06_locked_user(driver):
    login(driver)
    wait(driver).until(EC.element_to_be_clickable((By.ID, 'react-burger-menu-btn'))).click()
    wait(driver).until(EC.element_to_be_clickable((By.ID, 'logout_sidebar_link'))).click()
    wait(driver).until(EC.visibility_of_element_located(USERNAME))
    login(driver, 'locked_out_user', expect_success=False)
    error = wait(driver).until(EC.visibility_of_element_located(ERROR))
    SCREENSHOTS.mkdir(exist_ok=True)
    assert 'locked out' in error.text.lower(), error.text
    assert driver.save_screenshot(str(SCREENSHOTS / 'locked_user_error.png'))
