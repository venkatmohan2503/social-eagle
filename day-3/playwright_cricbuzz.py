import time
import re
from playwright.sync_api import Playwright, sync_playwright, expect

def test_recorded_script(playwright: Playwright) -> None:
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    
    page.goto("https://www.cricbuzz.com/")
    page.locator("img[alt='16th-match-international-league-t20-2026']")    
    page.screenshot(path="cricbuzz.png", full_page=True)
    browser.close()