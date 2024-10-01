import time
from crawler_voz_bs4 import BS4_Crawler
import threading
from crawler_xamvn_bs4 import XAMVN_BS4
import datetime 
from crawler_otofun_bs4 import BS4_OTOFUN
from Browser import GET_HTML
from update import UPDATE
from crawler_reddit_praw import Reddit_Crawl
import json 
from datetime import datetime
import queue
def run_voz():
    time.sleep(10)
    while True:
        try:
            print(f"{datetime.now()} ========== START : Crawl VOZ")
            url =GET_HTML(url='https://voz.vn/whats-new/posts/', domain='voz.vn').link_voz()
            crawler = BS4_Crawler()
            crawler.get_link(url=url)
            crawler.crawl_post()
        except:
            print(f'{datetime.now()} ERROR VOZ')
            pass
        time.sleep(1201)
    
def run_xamvn():
    while True:
        try:
            print(f"{datetime.now()} ========== START : Crawl XAMVN")
            bs4_xamvn = XAMVN_BS4()
            query = "https://xamvn"
            domain = bs4_xamvn.get_google_results(query=query)
            print(f"domain:===================================>{domain}")
            url = f"{domain}/whats-new/posts/"       
            cookie = bs4_xamvn.cookies(domain)
            bs4_xamvn.get_link(url=url, domain=domain, cookie=cookie)
            bs4_xamvn.get_full_articles(domain=domain, cookie=cookie)
        except:
            print(f'o day{datetime.now()} ERROR XAMVN')
            pass
        time.sleep(600)
    
def run_otofun():
    time.sleep(7)
    while True:
        try:
            print(f"{datetime.now()} ========== START : Crawl OTOFUN")
            bs4_otofun = BS4_OTOFUN() 
            url ="https://www.otofun.net/whats-new/posts/"
            bs4_otofun.get_link(url)
            bs4_otofun.crawler()
        except:
            print(f'{datetime.now()} ERROR OTOFUN')
            pass
        time.sleep(2460)
        
def run_reddit():
    time.sleep(3)
    while True:
        try:
            print(f"{datetime.now()} ========== START : Crawl REDDIT")
            reddit_crawl = Reddit_Crawl() 
            reddit_crawl.get_all_link_in_groups()
            reddit_crawl.extract_post_reddit()
        except Exception as e:
            print(f'{datetime.now()} ERROR REDDIT')
            pass
        time.sleep(5220)
        
        
def update_days_ago(days_start,days_end,time_update):
    while True:
        current_hour = datetime.now().hour
        start_time = time.time()
        link_queue_update = queue.Queue()
        if current_hour == time_update:
            update = UPDATE()
            crawler = BS4_Crawler()
            bs4_xamvn = XAMVN_BS4()
            query="xamvn"
            domain = bs4_xamvn.get_google_results(query=query) 
            cookie = bs4_xamvn.cookies(domain=domain)
            bs4_otofun = BS4_OTOFUN() 
            reddit_crawl = Reddit_Crawl()
            time_days_start = update.formatted_days(days_ago=days_start)
            time_days_end = update.formatted_days(days_ago=days_end)
            
            link_queue_update = update.link_update(days_start=time_days_start,days_end=time_days_end)
        while not link_queue_update.empty():   
            link = link_queue_update.get()
            # link ="https://voz.vn/t/de-xuat-lao-dong-dong-khoan-bi-no-bhxh-de-huong-che-do.966554/post-32026734"
            print(f"⏳ Cập nhật dữ liệu đang diễn ra cho...⏳{link}")
            try:
                if "xamvn" in link:
                    platform = "xamvn"
                elif "otofun.net" in link:
                    platform = "otofun"
                elif "reddit.com" in link:
                    platform = "reddit"
                else:
                    platform = "voz"

                if platform == "xamvn":
                    bs4_xamvn.get_full_articles_update(link,domain,cookie)
                elif platform == "otofun":
                    bs4_otofun.crawler_update(link)
                elif platform == "reddit":
                    reddit_crawl.extract_post_reddit_update(link)
                else:
                    crawler.crawl_post_update(link)
                print(f"Cập nhật dữ liệu thành công cho 1 post từ {platform}------->>>>>>>>>>> osint")
            except:
                print(f"lỗi link update :{link}")
                pass
        end_time = time.time()
        elapsed_time = int(end_time - start_time)
        time_sleep = 86400 - elapsed_time
        time.sleep(time_sleep)
    
    
if __name__ == "__main__":
        voz_thread = threading.Thread(target=run_voz)
        xamvn_thread = threading.Thread(target=run_xamvn)
        otofun_thread = threading.Thread(target=run_otofun)
        reddit_thread = threading.Thread(target=run_reddit)     
        xamvn_thread.start()  
        otofun_thread.start()
        voz_thread.start()
        reddit_thread.start()
        with open("dev_config.json", 'r') as file_json:
            data = json.load(file_json)
        config = data[2]
        time_update =config.get('time_update',None)
        time_start_1day_ago =config.get('time_start_1day_ago',None)
        time_end_1day_ago =config.get('time_end_1day_ago',None)
        time_start_7day_ago =config.get('time_start_7day_ago',None)
        time_end_7day_ago =config.get('time_start_7day_ago',None)
        
    # updating --------------> 
        update_1day_ago=threading.Thread(target=update_days_ago,args=(time_start_1day_ago,time_end_1day_ago,time_update))
        update_7day_ago=threading.Thread(target=update_days_ago,args=(time_start_7day_ago,time_end_7day_ago,time_update))
        update_1day_ago.start()# updating from 1 day ago --------------> 
        update_7day_ago.start()# updating from 7 day ago --------------> 
    