import requests
from bs4 import BeautifulSoup
import datetime
import time
import re
import json 
from crawler_xamvn_bs4 import XAMVN_BS4
def cookies(domain):
        with open("dev_config.json", 'r') as file_json:
            data = json.load(file_json)
            cookie = {
            "cf_clearance": 'amk1Vjw_osbdUVl5owoyyPpDHXH55L5A71Mu5nZ3fiQ-1725953184-1.2.1.1-mBtAY2S9sJ3RL0FZWOWFzpNG1UMNi2I5iUWmbprtvgTlylDCXNy3ARL1oQYysp3PfD8VpBs..HwhCwyiImbtxMzprI8UFu3HLu_RwjO0aPA7qJvfVJwn4Ht08InxbiYx3ec3fMt03V401Kr9rRyX02SDpFx6R3REZnRaGLloNnzCeDJqBaWfTSilVoqzmTOpD16iP7DGK0g4idJ2xfDMzvnLqMXkOzSoZwrXTGKKpsFsiKvgDbph4ed7A0R6pGW_Phe4oMQ2iBY_KhBEMyAkIONlva8AS6_KKBJEzT_gFAg0aeoAw1VzLkASpwuCeL2Bd0ZJDO_mSbDiq9opLYelj8dB8gUvrPSXrY4CEihOuHcCo5FFzj6_shmKx0xEEndBG2wdLBESeuqhIJGsaH2gNzrWIRnWa35iipx0hkmaJ2g'
            }
            proxies = {
            'http': f'http://192.168.143.101:4000',
            'https': f'http://192.168.143.101:4000'
        }

            headers = {
                'Upgrade-Insecure-Requests': '1',
                'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36',
                'sec-ch-ua': '"Not)A;Brand";v="99", "Google Chrome";v="127", "Chromium";v="127"',
                'sec-ch-ua-mobile': '?0',
                'sec-ch-ua-platform': '"Linux"',
        }
            try:
                response = requests.get(url=domain, cookies=cookie,headers=headers,proxies=proxies).status_code
            except:
                 pass
            return response
if __name__ == "__main__":
    domain = "https://xamvn.tech"
    cookies =cookies(domain)
    print(f"{cookies}")
     