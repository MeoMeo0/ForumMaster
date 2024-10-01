import json
import re
import os
from urllib.parse import urlparse

from CloudflareBypasser import CloudflareBypasser
from DrissionPage import ChromiumPage, ChromiumOptions
from pydantic import BaseModel
from typing import Dict
import argparse

# Check if running in Docker mode

# Function to bypass Cloudflare protection
def bypass_cloudflare(url: str, retries: int, log: bool) -> ChromiumPage:
    from pyvirtualdisplay import Display

    # Chromium options arguments
    arguments = [
        # "--remote-debugging-port=9222",  # Add this line for remote debugging
        "-no-first-run",
        "-force-color-profile=srgb",
        "-metrics-recording-only",
        "-password-store=basic",
        "-use-mock-keychain",
        "-export-tagged-pdf",
        "-no-default-browser-check",
        "-disable-background-mode",
        "-enable-features=NetworkService,NetworkServiceInProcess,LoadCryptoTokenExtension,PermuteTLSExtensions",
        "-disable-features=FlashDeprecationWarning,EnablePasswordsAccountStorage",
        "-deny-permission-prompts",
        "-disable-gpu",
        "-accept-lang=en-US",
        #"-incognito" # You can add this line to open the browser in incognito mode by default 
    ]

    browser_path = "/usr/bin/google-chrome"    
    if DOCKER_MODE:
        # Start Xvfb for Docker
        display = Display(visible=0, size=(1920, 1080))
        display.start()

        options = ChromiumOptions()
        options.set_argument("--auto-open-devtools-for-tabs", "true")
        options.set_argument("--remote-debugging-port=9222")
        options.set_argument("--no-sandbox")  # Necessary for Docker
        options.set_argument("--disable-gpu")  # Optional, helps in some cases
        options.set_paths(browser_path=browser_path).headless(False)
    else:
        options = ChromiumOptions()
        options.set_argument("--auto-open-devtools-for-tabs", "true")
        # options.set_paths(browser_path=browser_path).headless(False)
        options.headless(False)

    driver = ChromiumPage(addr_or_opts=options)
    try:
        driver.get(url)
        cf_bypasser = CloudflareBypasser(driver, retries, log)
        cf_bypasser.bypass()
        return driver
    except Exception as e:
        driver.quit()
        if DOCKER_MODE:
            display.stop()  # Stop Xvfb
        raise e


# Endpoint to get cookies
def get_cookies(url: str, retries: int = 5):
    try:
        driver = bypass_cloudflare(url, retries, log)
        cookies = driver.cookies()
        user_agent = driver.user_agent
        driver.quit()
        return cookies,user_agent
    except Exception as e:
        print("Eror")


# Main entry point
if __name__ == "__main__":
    DOCKER_MODE = os.getenv("DOCKERMODE", "false").lower() == "true"
    parser = argparse.ArgumentParser(description="Cloudflare bypass api")

    parser.add_argument("--nolog", action="store_true", help="Disable logging")
    parser.add_argument("--headless", action="store_true", help="Run in headless mode")

    args = parser.parse_args()
    if args.headless and not DOCKER_MODE:
        from pyvirtualdisplay import Display

        display = Display(visible=0, size=(1920, 1080))
        display.start()
    if args.nolog:
        log = False
    else:
        log = True
    url="https://nopecha.com/captcha"
    cookies,user_agent=get_cookies(url)
    for cookie in cookies:
        if isinstance(cookie, dict):  # Kiểm tra nếu cookie là từ điển
            if 'cf_clearance' in cookie['name']:
                cookie_cf = {
                    cookie['name']: cookie['value'],
                }
                break
    print(cookie_cf)

