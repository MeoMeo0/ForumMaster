import time
import http.client
import requests
import json
# from CloudflareBypasser import CloudflareBypasser
# from DrissionPage import ChromiumPage, ChromiumOptions
import time
import dotenv
import os
from CloudflareBypasser import CloudflareBypasser
from DrissionPage import ChromiumPage, ChromiumOptions
import argparse
dotenv.load_dotenv()

class ChromeBrowser:
    def __init__(self, proxy=None,reset=1):
        self.browser = None
        self.context = None
        self.page = None
        self.proxy_host = os.getenv('PROXY_HOST')
        self.proxy_port = os.getenv('PROXY_PORT')
        self.master_port = os.getenv('API_PORT_MASTER')
        if self.proxy_host and self.proxy_port:
            self.proxy = f'{self.proxy_host}:{self.proxy_port}'
        else:
            self.proxy = None
        self.reset = reset
        self.DOCKER_MODE = os.getenv("DOCKERMODE", "false").lower() == "true" 

    def bypass_cloudflare(self,url: str, retries: int, log: bool) -> ChromiumPage:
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
        if self.DOCKER_MODE:
            # Start Xvfb for Docker
            display = Display(visible=0, size=(1920, 1080))
            display.start()

            options = ChromiumOptions()
            options.set_argument("--auto-open-devtools-for-tabs", "true")
            options.set_argument("--remote-debugging-port=9222")
            options.set_argument("--no-sandbox")
            options.set_argument("--incognito")  # Necessary for Docker
            options.set_argument("--disable-gpu")  # Optional, helps in some cases
            options.set_argument(f"--proxy-server={self.proxy_host}:{self.proxy_port}")
            options.set_paths(browser_path=browser_path).headless(False)
        else:
            options = ChromiumOptions()
            options.set_argument(f'--proxy-server={self.proxy_host}:{self.proxy_port}')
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
            if self.DOCKER_MODE:
                display.stop()  # Stop Xvfb
            raise e


    # Endpoint to get cookies
    def get_cookies(self,url: str, retries: int = 5):
        parser = argparse.ArgumentParser(description="Cloudflare bypass api")

        parser.add_argument("--nolog", action="store_true", help="Disable logging")
        parser.add_argument("--headless", action="store_true", help="Run in headless mode")

        args = parser.parse_args()
        if args.headless and not self.DOCKER_MODE:
            from pyvirtualdisplay import Display
            display = Display(visible=0, size=(1920, 1080))
            display.start()
            time.sleep(4)
        if args.nolog:
            log = False
        else:
            log = True        
        try:
            if self.reset == 1:
                self.check_status_proxy()
                self.change_ip_proxy()
            try:
                driver = self.bypass_cloudflare(url, retries, log)
            except Exception as e:
                print(e)
                pass
            cookies = driver.cookies()
            driver.quit()
            return cookies
        except Exception as e:
            pass
    # def cookie(self,domain):
    #     options = ChromiumOptions()
    #     path = r'/usr/bin/google-chrome'
    #     ChromiumOptions().set_browser_path(path).save()
    #     arguments = [
    #         "-no-sandbox",
    #         "-no-first-run",
    #         "-force-color-profile=srgb",
    #         "-metrics-recording-only",
    #         "-password-store=basic",
    #         "-use-mock-keychain",
    #         "-export-tagged-pdf",
    #         "-no-default-browser-check",
    #         "-disable-background-mode",
    #         "-enable-features=NetworkService,NetworkServiceInProcess,LoadCryptoTokenExtension,PermuteTLSExtensions",
    #         "-disable-features=FlashDeprecationWarning,EnablePasswordsAccountStorage",
    #         "-deny-permission-prompts",
    #         "-disable-gpu",
    #         "-accept-lang=en-US",
    #         '-remote-debugging-port=9222'
    #     ]

    #     for argument in arguments:
    #         options.set_argument(argument)

    #     driver = ChromiumPage(addr_or_opts=options)
    #     driver.clear_cache()
    #     driver.get('about:blank')
    #     driver.get(f'{domain}')

    #     cf_bypasser = CloudflareBypasser(driver)
    #     cf_bypasser.bypass()
    #     time.sleep(3)
    #     cookies = driver.cookies()
    #     for cookie in cookies:
    #         cookie_cf ={
    #             cookie['name']:cookie['value'],
    #         }
    #         break
    #     print("cookie: ", cookie_cf)
    #     time.sleep(1)
    #     driver.quit()
    #     return cookie_cf
                        

        # if self.fake==1:
        #     if len(pages) > 1:
        #         pages[0].close()
    def change_ip_proxy(self):
        print(f"Change IP Public of Proxy: {self.proxy}")
        url = f'http://{self.proxy_host}:{self.master_port}/reset?proxy={self.proxy_port}'
        response = requests.post(url)
        time.sleep(10)
    def check_status_proxy(self):
        print(f"Check status proxy {self.proxy}")
        url=f'http://{self.proxy_host}:{self.master_port}/status?proxy={self.proxy}'
        response = requests.post(url)
        json_res=json.loads(response.text)
        if json_res['status'] is True:
            return True
        else:
            return False  

class GET_HTML:
    def __init__(self, url, domain):
        self.url = url
        self.domain = domain
        self.proxy_host = os.getenv('PROXY_HOST')
        self.proxy_port = os.getenv('PROXY_PORT')
        self.master_port = os.getenv('API_PORT_MASTER')
        if self.proxy_host and self.proxy_port:
            self.proxy = f'{self.proxy_host}:{self.proxy_port}'
        else:
            self.proxy = None  
    def link_voz(self):
            start_time = time.time()
            proxy_host =  self.proxy_host
            proxy_port = self.proxy_port
            conn = http.client.HTTPSConnection(proxy_host, proxy_port)
            target_host = self.domain
            target_path = str(self.url).replace(f'https://{self.domain}','')
            cookies =[
            {
                "domain": "voz.vn",
                "expirationDate": 1746691157.708455,
                "name": "xf_user",
                "path": "/",
                "value": "1981847%2CY4VHu0bIFOZxMlH5IrqAwZc_9ERFHEXvMX7w2bI_"
            }]
            cookie_string = '; '.join(f"{cookie['name']}={cookie['value']}" for cookie in cookies)
            headers = {
                'Upgrade-Insecure-Requests': '1',
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36 Edg/123.0.0.0',
                'sec-ch-ua': '"Microsoft Edge";v="123", "Not:A-Brand";v="8", "Chromium";v="123"',
                'sec-ch-ua-mobile': '?0',
                'sec-ch-ua-platform': '"Windows"',
                'Cookie': cookie_string
            }
            conn.set_tunnel(target_host)
            conn.request(
                'GET',
                f'{target_path}',
                headers=headers

            )
            end_time = time.time()
            elapsed_time = end_time - start_time
            print(f"Time get reponse: {elapsed_time} giây")
            link = conn.getresponse().headers['location']
            return link      
          
    def get_html(self):
            proxy_host =  self.proxy_host
            proxy_port = self.proxy_port
            conn = http.client.HTTPSConnection(proxy_host, proxy_port)
            target_host = self.domain
            target_path = str(self.url).replace(f'https://{self.domain}','')
            cookies =[
            {
                "domain": "voz.vn",
                "expirationDate": 1796775961,
                "name": "xf_user",
                "path": "/",
                "value": "1981847%2CY4VHu0bIFOZxMlH5IrqAwZc_9ERFHEXvMX7w2bI_"
            }]
            cookie_string = '; '.join(f"{cookie['name']}={cookie['value']}" for cookie in cookies)
            headers = {
                'Upgrade-Insecure-Requests': '1',
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36 Edg/123.0.0.0',
                'sec-ch-ua': '"Microsoft Edge";v="123", "Not:A-Brand";v="8", "Chromium";v="123"',
                'sec-ch-ua-mobile': '?0',
                'sec-ch-ua-platform': '"Windows"',
                'Cookie': cookie_string
            }
            conn.set_tunnel(target_host)
            conn.request(
                'GET',
                f'{target_path}',
                headers=headers

            )
            response = conn.getresponse()
            data = response.read()
            html = data.decode('utf-8')
            return html

class GET_HTML_REQUEST:
    def __init__(self, url):
        self.url = url
    def get_html(self):
        response = requests.get(self.url)
        html = response.text
        return html
class GET_HTML_REQUEST_XamVN:
    def __init__(self, url):
        self.url = url
        self.proxy_host = os.getenv('PROXY_HOST')
        self.proxy_port = os.getenv('PROXY_PORT')
        self.master_port = os.getenv('API_PORT_MASTER')
    def get_html(self,cookie):
        proxies = {
            'http': f'http://{self.proxy_host}:{self.proxy_port}',
            'https': f'http://{self.proxy_host}:{self.proxy_port}'
        }

        headers = {
            'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36',
}
        response = requests.get(self.url, cookies=cookie,headers=headers,proxies=proxies)
        html =response.text
        return html
    
class GET_HTML_REQUEST_Voz:
    def __init__(self, url):
        self.url = url
        self.proxy_host = os.getenv('PROXY_HOST')
        self.proxy_port = os.getenv('PROXY_PORT')
        self.master_port = os.getenv('API_PORT_MASTER')
    def get_html(self):     
            session = requests.Session()
            proxies = {
            'http': f'http://{self.proxy_host}:{self.proxy_port}',
            'https': f'http://{self.proxy_host}:{self.proxy_port}'
            }
            cookies =[
            {
                "domain": "voz.vn",
                "expirationDate": 1846611157.708455,
                "name": "xf_user",
                "path": "/",
                "value": "1981847%2CY4VHu0bIFOZxMlH5IrqAwZc_9ERFHEXvMX7w2bI_"
            }]
            cookie_string = '; '.join(f"{cookie['name']}={cookie['value']}" for cookie in cookies)
            headers = {
                'Upgrade-Insecure-Requests': '1',
                'User-Agent': 'Mozilla/5.0 (Windows NT 5.1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/45.0.2454.85 Safari/537.36',
                'sec-ch-ua': '"Microsoft Edge";v="123", "Not:A-Brand";v="8", "Chromium";v="123"',
                'sec-ch-ua-mobile': '?0',
                'sec-ch-ua-platform': '"Windows"',
                'Cookie': cookie_string
            }
            session.headers.update(headers)
            session.proxies.update(proxies)
            rsp = session.get(self.url,verify=False)
            #response = conn.getresponse()
            data = rsp.text
            return data
        
# url = "https://voz.vn/whats-new/posts/12217738/"
# request_ = GET_HTML_REQUEST_Voz(url)
# response = request_.get_html()
# with open("rsp.text", "w", encoding="utf-8") as f:
#     f.write(response)