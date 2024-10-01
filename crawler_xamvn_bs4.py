import requests
from bs4 import BeautifulSoup
import datetime
import time
import re
import json
import dotenv,os
from Browser import GET_HTML_REQUEST_XamVN,ChromeBrowser
from queue import Queue
from Post import PostForumz
from kafka_ncs_temp import push_kafka,push_kafka_update
dotenv.load_dotenv()
class XAMVN_BS4:
    def __init__(self):
        self.link_queue = Queue()
        json_file_path = 'dev_config.json'
        with open(json_file_path, 'r') as file:
                data = json.load(file)
                config = data[0]
        self.proxy_port=config['proxy']
        self.proxy_host = os.getenv('PROXY_HOST')
        self.proxy_port = os.getenv('PROXY_PORT')
        self.reset=config['use_proxy']
        
    def get_google_results(self,query):
        url = f"https://www.google.com/search?q={query}&tbs=qdr:d"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/94.0.4606.81 Safari/537.36"
        }
        response = requests.get(url, headers=headers)
        soup = BeautifulSoup(response.text, 'html.parser')
        with open ('domain.txt','r') as file :
            lines= file.readlines()
            file.close()
            domains=[line.strip() for line in lines]
        for g in soup.find_all('cite', class_='qLRx3b tjvcx GvPZzd cHaqb'):
            link = g.contents[0].strip()
            if "https://xamvn" in link :
                link_standard = link
                if self.exam_domain(link_standard,domains)== True:
                    return link_standard 
        return 0
        
    def exam_domain(self,link_standard,domains):
        for domain in domains:
            if domain == link_standard:
                return False
        return True          
    def get_new_cookies(self,domain):
        Browser=ChromeBrowser(proxy=self.proxy_port,reset=self.reset) 
        cookies = Browser.get_cookies(domain)
        cookie_cf={}
        for cookie in cookies:
            if cookie['name'] == "cf_clearance":
                cookie_cf ={
                    cookie['name']:cookie['value'],
                }
                break
        return cookie_cf
    def cookies(self,domain):
        with open("dev_config.json", 'r') as file_json:
            data = json.load(file_json)
            cookie = data[4]
            proxies = {
            'http': f'http://{self.proxy_host}:{self.proxy_port}',
            'https': f'http://{self.proxy_host}:{self.proxy_port}'
        }

            headers = {
                'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36',
        }
            response = 0
            try:
                response = requests.get(url=domain,cookies=cookie,headers=headers,proxies=proxies).status_code
            except:
                pass
            if response == 200:
                return cookie
            else:
                print("START GET NEW COOKIE")
                cookie=self.get_new_cookies(domain)
                data[4] = cookie  # Thay thế trực tiếp phần tử thứ 4 (vị trí index 3)
            # Bước 3: Ghi lại file JSON
                with open("dev_config.json", 'w') as file_json:
                    json.dump(data, file_json, indent=4)
                with open("dev_config.json", 'r') as file_json:
                    data = json.load(file_json)
                    cookie_cf = data[4]
                # if cookie_cf == cookie:
                #     print("giong")
                # else:
                #     print("cookie sau khi dump roi lay ra ko giong")
                return cookie_cf

    
    
    def extract_number(self,text):
        match = re.search(r"<dd>(\d+)</dd>", text)
        if match:
            return match.group(1)
        else:
            return '0'
    
    def get_link(self,url,domain,cookie):
        today = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        midnight_timestamp = int(today.timestamp())
        current_time = time.time()
        time_40_minutes_ago = current_time - 40 * 60
        time_40_minutes_ago = int(datetime.datetime.fromtimestamp(time_40_minutes_ago).timestamp())
        path_crawled='crawled_link_xamvn.txt'
        with open(path_crawled, 'r') as file:
            lines = file.readlines()
        link_crawled=[line.strip() for line in lines]
        next_link=''
        while next_link!=None:
            request_ = GET_HTML_REQUEST_XamVN(url)            
            response = request_.get_html(cookie)
            soup = BeautifulSoup(response,'html.parser')
            try:
                next_link_tag = soup.select_one('a.pageNav-jump.pageNav-jump--next')
                next_link = next_link_tag['href']
                url = f"{domain}{next_link}"
            except:
                next_link = None
            
            div_elements = soup.select('div.structItem-cell.structItem-cell--main')
            div_times = soup.select('div.structItem-cell.structItem-cell--latest')
            div_view_replys = soup.select('div.structItem-cell.structItem-cell--meta')
            for div_element,div_time,div_view_reply in zip(div_elements,div_times,div_view_replys):
                try:
                    reaction_txt = div_view_reply.get_text().split('\n')
                    comment = self.convert_unit_to_num(str(reaction_txt[3]))
                    views = self.convert_unit_to_num(str(reaction_txt[7]))
                    element_href = div_element.select_one('div.structItem-title')
                    a=element_href.select_one('a')
                    href=a['href'] # Link bài
                    test_href = f'{domain}{href}'
                    div_time_post = div_element.select_one('div.structItem-minor')
                    time_post = div_time_post.select_one('time')
                    time_post = int(time_post['data-timestamp']) # thời gian đăng
                    div_time_react = div_time.select_one('time')
                    time_react = int(div_time_react['data-timestamp']) # thời gian phản hồi                 
                    if test_href not in link_crawled and time_post >= midnight_timestamp  and time_react >= time_40_minutes_ago:
                        link = f'{domain}{href}|{comment}|{views}'
                        print(f'---------->>>>>>>>> Put {link} to Queue')
                        self.link_queue.put(f'{link}')
                        with open('crawled_link_xamvn.txt','a',encoding='utf8') as file:
                            file.write(f'{domain}{href}\n')
                            file.close()
                        current_hour = datetime.datetime.now().hour
                        if current_hour ==0:
                            with open('crawled_link_xamvn.txt','w',encoding='utf8') as file:
                                file.write(f'{domain}{href}\n')
                                file.close()
                    elif time_react < time_40_minutes_ago:
                            print("Đã lấy hết link bài mới trong 40 phut gan day trên xamvn")
                            time.sleep(2)                        
                            return
                except Exception as e:
                        print(f'An exception occurred: {e}')
                        continue  

    def convert_unit_to_num (self,txt):
            numbers = (re.findall(r'\d+', txt))[0]
            try:
                words = (re.findall(r'[a-zA-Z]+', txt))[0]
            except:
                words=''
                pass
            if words == 'K':
                return int(float(numbers) * 1000)
            elif words == 'M':
                return int(float(numbers) * 1000000)
            elif words == 'B':
                return int(float(numbers) * 1000000000)
            else:
                return int(numbers)

    def get_reactions(self,url,domain,cookie):
            gt1 = GET_HTML_REQUEST_XamVN(url=url)
            html_content = gt1.get_html(cookie)
            list_like = []
            list_angry = []
            list_wow = []
            list_haha = []
            list_love = []
            soup = BeautifulSoup(html_content, 'html.parser')
            reaction_row = soup.select('li.block-row.block-row--separated')
            for r in reaction_row:
                data = {}
                list_like = []
                list_angry = []
                # Lấy avatar, link, id, name
                author_information = r.select_one('a.avatar.avatar--s')
                author_id = f"xamvn_{author_information['data-user-id']}"
                author_link = domain + author_information['href']
                try:
                    avatar = domain + author_information.select_one('img')['src']
                except:
                    avatar = ''
                    pass
                author = r.select_one('a.username').get_text()
                # Lấy role và thông tin location
                try:
                    role = r.select_one('span.userTitle').get_text()
                except:
                    role=''
                    pass
                try:
                    presentation = r.select_one('a.u-concealed')
                except:
                    presentation = ''
                    pass
                try:
                    location_link = domain +  presentation['href']
                except:
                    location_link = ''
                    pass
                try:
                    location = presentation.get_text()
                except:
                    location = ''
                    pass
                # Lấy [messages, reaction score, points]
                minor = r.select('dd')
                arr_num=[]
                for m in minor:
                    arr_num.append(int(m.get_text().replace(',','')))
                if len(arr_num) < 3:
                    arr_num.append(0)
                # Lấy thời gian thả cảm xúc
                reacted_time = int(r.select_one('time.u-dt')['data-timestamp'])
                
                # DATA
                data['author_id'] = author_id
                data['author'] = author
                data['author_link'] = author_link
                data['avatar'] = avatar
                data['role'] = role
                data['location'] = location
                data['link_location'] = location_link
                data['messages'] = arr_num[0]
                data['reactions_points'] = arr_num[1]
                data['points'] = arr_num[2]
                data['reacted_time'] = reacted_time
                # Lấy id cảm xúc (1-ưng,2-phẫn nộ)
                id_reactions = r.select_one('div.contentRow-extra').select_one('span')['data-reaction-id']
                if id_reactions=='1':
                    list_like.append(data)
                elif id_reactions=='2':
                    list_love.append(data)
                elif id_reactions=='3':
                    list_haha.append(data)
                elif id_reactions=='4':
                    list_wow.append(data)
                elif id_reactions=='6':
                    list_angry.append(data)
            return list_like, list_angry, list_love, list_haha, list_wow

    def extract_spotlight_post(self,a,soup,source_id_post,title,comments,views,domain,cookie):
        now = datetime.datetime.now()
        time_crawl = int(now.timestamp())
        data = {}
        list_like = []
        list_angry = []
        list_love = []
        list_haha = []
        list_wow  = []
        id = source_id_post
        share_link = []
        # Lấy link share nếu có sau đó xóa
        try:
            share_div = a.select('div.bbCodeBlock.bbCodeBlock--unfurl.js-unfurl.fauxBlockLink')
            for s in share_div:
                share_link.append(s['data-url'])
                s.decompose()
        except:
            pass
        
        # Lấy ảnh

        arr_image_link = []
        try:
            bbwrapper_div = soup.select_one('div.bbWrapper')

            # Find all img tags within the bbWrapper div
            img_tags = bbwrapper_div.select('img')
            for e in img_tags:
                image_link = e['data-url']
                arr_image_link.append(image_link)
                e.decompose()

        except:
            pass 

        # Lấy link và id tác giả
        author_information = a.select('a.avatar.avatar--m')
        author_link = domain + author_information[0]['href']
        author_id = f"xamvn_{str(author_information[0]['data-user-id'])}"
        author = a.select_one('a.username').get_text()

        # Lấy thời gian đăng bài
        created_time = int(soup.select_one('time.u-dt')['data-timestamp'])
        
        # Lấy link bài post
        li = a.select_one('li.u-concealed')
        link_post = domain + li.select_one('a')['href']
        # Lấy link avatar tác giả
        try:
            author_avatar = domain + author_information[0].select_one('img')['src']
        except:
            author_avatar = ''
            pass
        # Lấy video
        videos = []
        try:
            media_wrapper = a.select_one('div.bbWrapper')
            iframe = media_wrapper.select('iframe')
            for m in iframe:
                videos.append(m['src'])
            # media_wrapper.decompose()
        except:
            pass
        # Lấy content bài viết
        content = a.select_one('div.message-content.js-messageContent').get_text().replace('\n\n\n\n','\n')
        # Lấy link cảm xúc (nếu có)
        try:
            reactions_link = domain + a.select_one('a.reactionsBar-link')['href']
        except:
            reactions_link = None
            pass
        if reactions_link is not None :
            (list_like, list_angry, list_love, list_haha, list_wow) = self.get_reactions (url=reactions_link,domain=domain,cookie =cookie)
        data['type'] = 'xamvn post'
        data['id'] = id
        data['time_crawl'] = time_crawl
        data['link'] = link_post
        data['created_time'] = created_time
        data['author'] = author
        data['author_link'] = author_link
        data['author_id'] = author_id
        data['avatar'] = author_avatar
        data['title'] = title
        data['content'] = content
        data['image_url'] = arr_image_link
        data['out_links'] = share_link
        data['source_id'] = ''
        data['comment'] = int(comments)
        data['view'] = int(views)
        data['like'] = len(list_like)
        data['list_like'] = list_like
        data['angry'] = len(list_angry)
        data['list_angry'] = list_angry
        data['love'] = len(list_love)
        data['list_love'] = list_love
        data['haha'] = len(list_haha)
        data['list_haha'] = list_haha
        data['wow'] = len(list_wow)
        data['list_wow'] = list_wow
        data['video'] = videos
        return data

    def extract_comment(self,a,soup,source_id_post,title,comments,views,domain,cookie):
        now = datetime.datetime.now()
        time_crawl = int(now.timestamp())
        data = {}
        list_like = []
        list_angry = []
        list_love = []
        list_haha = []
        list_wow  = []
        id = a['id']
        author = a['data-author']
        try:
            itemtype = a['itemtype']
        except:
            itemtype = None
            pass
        if itemtype:
            object_type = 'xamvn comment'
            title = ''
            source_id = source_id_post
            comments = 0
            views = 0
            try:
                blockquote = a.select('blockquote.bbCodeBlock.bbCodeBlock--expandable.bbCodeBlock--quote.js-expandWatch')
                for b in blockquote:
                    id = 'js-post-'+str(b['data-source']).split('post: ')[-1] + '.' + a['id'] 
                    b.decompose()
                
            except:
                pass        

            # Xóa nút mở rộng
            expandLink_button = a.select('div.bbCodeBlock-expandLink.js-expandLink')
            for ex in expandLink_button :
                ex.decompose()
            share_link = []
            e_share_link= a.select('div.bbCodeBlock.bbCodeBlock--unfurl.js-unfurl.fauxBlockLink')
            for e_s in e_share_link:
                share_link.append(e_s['data-url'])
                e_s.decompose()

            # Lấy link ảnh sau đó xóa thẻ ảnh ( loại bỏ chú thích ảnh )
            arr_image_link = []
            try:
                e_image_link=a.select('img.bbImage')
                for e in e_image_link:
                    image_link = e['data-url']
                    arr_image_link.append(image_link)
                    e.decompose()
            except:
                pass    
            # Lấy thời gian đăng bài
            created_time = int(soup.select_one('time.u-dt')['data-timestamp'])
            
            # Lấy link bài post
            li = a.select_one('li.u-concealed')
            link_post = domain + li.select_one('a')['href']
            
            
            # Lấy nội dung post
            content= a.select("div.bbWrapper")[0].get_text().replace('\n\n\n\n','')
            
            # Lấy link và id tác giả
            author_information = a.select('a.avatar.avatar--m')
            author_link = domain + author_information[0]['href']
            author_id = f"xamvn_{str(author_information[0]['data-user-id'])}"
            # Lấy link avatar tác giả
            try:
                author_avatar = domain + author_information[0].select_one('img')['src']
            except:
                author_avatar = ''
                pass
            # Lấy video
            videos = []
            try:
                media_wrapper = a.select_one('bbMediaWrapper')
                iframe = media_wrapper.select('iframe')
                for m in iframe:
                    videos.append(m['src'])
                media_wrapper.decompose()
            except:
                pass

            # Lấy link cảm xúc (nếu có)
            try:
                reactions_link = domain + a.select_one('a.reactionsBar-link')['href']
            except:
                reactions_link = None
                pass
            if reactions_link is not None :
                (list_like, list_angry, list_love, list_haha, list_wow) = self.get_reactions (url=reactions_link,domain=domain,cookie=cookie)
            # POST
            data['type'] = object_type
            data['id'] = id
            data['time_crawl'] = time_crawl
            data['link'] = link_post
            data['created_time'] = created_time
            data['author'] = author
            data['author_link'] = author_link
            data['author_id'] = author_id
            data['avatar'] = author_avatar
            data['title'] = title
            data['content'] = content
            data['image_url'] = arr_image_link
            data['out_links'] = share_link
            data['source_id'] = source_id
            data['comments'] = int(comments)
            data['view'] = int(views)
            data['like'] = len(list_like)
            data['list_like'] = list_like
            data['angry'] = len(list_angry)
            data['list_angry'] = list_angry
            data['love'] = len(list_love)
            data['list_love'] = list_love
            data['haha'] = len(list_haha)
            data['list_haha'] = list_haha
            data['wow'] = len(list_wow)
            data['list_wow'] = list_wow
            data['video'] = videos
            return data

    def get_full_articles(self,domain,cookie):
        while not self.link_queue.empty():
            try:
                str_link = self.link_queue.get()
                split_link = str_link.split('|')
                url = split_link[0]
                comments = split_link[1]
                views = split_link[2]
                orignal_link = url
                next_page = 'true'
                page = 0 
                print(f"{datetime.datetime.now()}    Crawl all data of all pages xamvn from {url}")
                while next_page != None:
                    page = page + 1
                    _request = GET_HTML_REQUEST_XamVN(url = url)
                    html_content = _request.get_html(cookie)
                    with open ('html.txt','w',encoding ='utf-8') as file:
                        file.write(f'{html_content}')
                        file.close()
                    soup = BeautifulSoup(html_content, 'html.parser')
                    next_link_elm = soup.find('a', class_='pageNav-jump pageNav-jump--next')
                    next_link = next_link_elm['href'] if next_link_elm else None
                    if next_link == None :
                        next_page = None
                    else :
                        url = f"{domain}{next_link}"
                    
                    try:
                        article_post = soup.find('article')
                        source_id = article_post.get('id') if article_post else None
                        title_element = soup.find('div', class_='p-title')
                        for span in title_element.find_all('span'):
                            span.extract()
                        title_element = soup.find('div', class_='p-title')
                        title = title_element.get_text(strip=True) if title_element else ''        
                        if page <= 1:
                            try:
                                post= self.extract_spotlight_post(a=article_post,soup=soup,source_id_post=source_id,title=title,comments=comments,views=views,domain=domain,cookie=cookie)
                                push_kafka([PostForumz(**post)])
                                check = True
                            except Exception as e:
                                print(e)
                                check = False
                                pass
                        if check == True:
                            articles = soup.find_all('article', class_='message message--post js-post js-inlineModContainer')
                            for a in articles:
                                try:
                                # lấy content bài viết
                                    comment = self.extract_comment(a=a,soup=soup,source_id_post=source_id,title=title,comments=0,views=0,domain=domain,cookie=cookie)
                                    if comment != None :
                                        push_kafka_update([PostForumz(**comment)])
                                except Exception as e:
                                    print(e)
                                    pass
                    except :
                        pass

            except:
                continue
    def get_full_articles_update(self,link_queue,domain,cookie):
        url = link_queue
        next_page = 'true'
        page = 0 
        print(f"Crawl all data of all pages in xamvn from {url}")
        while next_page != None:
            page = page + 1
            _request = GET_HTML_REQUEST_XamVN(url = url)
            html_content = _request.get_html(cookie)
            with open ('html.txt','w',encoding ='utf-8') as file:
                file.write(f'{html_content}')
                file.close()
            soup = BeautifulSoup(html_content, 'html.parser')
            next_link_elm = soup.find('a', class_='pageNav-jump pageNav-jump--next')
            next_link = next_link_elm['href'] if next_link_elm else None
            if next_link == None :
                next_page = None
            else :
                url = f"{domain}{next_link}"
            
            try:
                article_post = soup.find('article')
                source_id = article_post.get('id') if article_post else None
                title_element = soup.find('div', class_='p-title')
                for span in title_element.find_all('span'):
                    span.extract()
                title_element = soup.find('div', class_='p-title')
                title = title_element.get_text(strip=True) if title_element else ''     
                articles = soup.find_all('article', class_='message message--post js-post js-inlineModContainer')   
                comments = len(articles)
                if page <= 1:
                    try:
                        post= self.extract_spotlight_post(a=article_post,soup=soup,source_id_post=source_id,title=title,comments=comments,views=0,domain=domain,cookie=cookie)
                        push_kafka_update([PostForumz(**post)])
                    except Exception as e:
                        print(e)
                        pass
                for a in articles:
                    try:
                    # lấy content bài viết
                        comment = self.extract_comment(a=a,soup=soup,source_id_post=source_id,title=title,comments=0,views=0,domain=domain,cookie=cookie)
                        if comment != None :
                            push_kafka_update([PostForumz(**comment)])
                    except Exception as e:
                        print(e)
                        pass
            except :
                pass