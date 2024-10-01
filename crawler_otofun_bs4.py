import bs4
import datetime
from queue import Queue
from Browser import GET_HTML_REQUEST
import time
import re
import pytz
import datetime as dt
from bs4 import BeautifulSoup
from kafka_ncs_temp import push_kafka,push_kafka_update
from Post import PostForumz
class BS4_OTOFUN :
    def __init__(self):
        self.link_queue = Queue()
        self.domain = 'https://www.otofun.net'

    def get_link(self,url):
        today = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        midnight_timestamp = int(today.timestamp())
        current_time = time.time()
        time_40_minutes_ago = current_time - 40 * 60
        time_40_minutes_ago = int(datetime.datetime.fromtimestamp(time_40_minutes_ago).timestamp())
        path_crawled='crawled_link_otofun.txt'
        with open(path_crawled, 'r') as file:
            lines = file.readlines()
        link_crawled=[line.strip() for line in lines]
        next_link=''
        while next_link!=None:
            request_ = GET_HTML_REQUEST(url)
            response = request_.get_html()
            soup = BeautifulSoup(response,'html.parser')
            try:
                next_link_tag = soup.select_one('a.pageNav-jump.pageNav-jump--next')
                next_link = next_link_tag['href']
                url = f"{self.domain}{next_link}"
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
                    test_href = f'{self.domain}{href}'
                    div_time_post = div_element.select_one('div.structItem-minor')
                    time_post = div_time_post.select_one('time')
                    time_post = int(time_post['data-time']) # thời gian đăng
                    div_time_react = div_time.select_one('time')
                    time_react = int(div_time_react['data-time']) # thời gian phản hồi                 
                    if test_href not in link_crawled and time_post >= midnight_timestamp  and time_react >= time_40_minutes_ago:
                        link = f'{self.domain}{href}|{comment}|{views}'
                        print(f'---------->>>>>>>>> Put {link} to Queue')
                        self.link_queue.put(f'{link}')
                        with open('crawled_link_otofun.txt','a',encoding='utf8') as file:
                            file.write(f'{self.domain}{href}\n')
                            file.close()
                        current_hour = datetime.datetime.now().hour
                        if current_hour ==0:
                            with open('crawled_link_otofun.txt','w',encoding='utf8') as file:
                                file.write(f'{self.domain}{href}\n')
                                file.close()
                    elif time_react < time_40_minutes_ago:
                            print("Đã lấy hết link bài mới trong 40 phut gan day trên OTOFUN")
                            time.sleep(2)                        
                            return
                except Exception as e:
                        print(f'An exception occurred: {e}')
                        continue  

    def get_reactions(self,url):
        list_like = []
        req = GET_HTML_REQUEST(url =  url)
        response_html = req.get_html()
        soup = bs4.BeautifulSoup(response_html, 'html.parser')
        reaction_row = soup.select('li.block-row.block-row--separated')
        for r in reaction_row:
            data = {}
            # Lấy avatar, link, id, name
            author_information = r.select_one('a.avatar.avatar--s')
            author_id = f"otofun_{author_information['data-user-id']}"
            author_link = self.domain + author_information['href']
            try:
                avatar = self.domain + author_information.select_one('img')['src']
            except:
                avatar = ''
                pass
            author = r.select_one('a.username').get_text()
            # Lấy role và thông tin location
            role = r.select_one('span.userTitle').get_text()
            try:
                presentation = r.select_one('a.u-concealed')
            except:
                presentation = ''
                pass
            try:
                location_link = self.domain +  presentation['href']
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
            reacted_time = int(r.select_one('time.u-dt')['data-time'])
            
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
            list_like.append(data)
        return list_like
    def crawler(self):
        while not self.link_queue.empty():
            try:
                combine_link = self.link_queue.get()
                split_link = str(combine_link).split('|')
                link = split_link[0]
                orginal_link = link.replace(self.domain,'')
                comments = split_link[1]
                views = split_link[2]
                next_page = 'true'
                stt = 0
                print(f"{datetime.datetime.now()}  Crawl post from otofun: {combine_link}")
                while next_page != None:
                    try:
                        req = GET_HTML_REQUEST(url =  link)
                        response_html = req.get_html()
                        soup = bs4.BeautifulSoup(response_html, 'html.parser')
                    except:
                        print("NO RESPONSE FROM OTOFUN")
                        return 
                    title = soup.select(".p-title-value")[0].get_text()
                    articles = soup.find_all('article', class_=['message', 'message--post', 'js-post', 'js-inlineModContainer'])
                    source_post_id = articles[0]['id'] 
                    try:
                        next_page = self.domain + soup.select_one('a.pageNav-jump.pageNav-jump--next')['href']
                        link = next_page
                    except:
                        next_page = None
                    for a in articles:
                        try:
                            post = self.extract_data(article= a ,stt=stt, comments=comments, source_post_id= source_post_id, title=title, views=views)
                            if stt==0:
                                push_kafka([PostForumz(**post)])  
                            else:
                                push_kafka_update([PostForumz(**post)]) 
                        except Exception as e:
                            print(e)
                            pass
                        stt += 1
            except:
                continue  
    def crawler_update(self,link_queue):
            try:
                next_page = 'true'
                stt = 0
                link = link_queue
                while next_page != None:
                    req = GET_HTML_REQUEST(url =  link)
                    response_html = req.get_html()
                    soup = bs4.BeautifulSoup(response_html, 'html.parser')                    
                    title = soup.select(".p-title-value")[0].get_text()
                    articles = soup.find_all('article', class_=['message', 'message--post', 'js-post', 'js-inlineModContainer'])
                    comments = len(articles) - 1
                    source_post_id = articles[0]['id'] 
                    try:
                        next_page = self.domain + soup.select_one('a.pageNav-jump.pageNav-jump--next')['href']
                        link = next_page
                    except:
                        next_page = None
                    for a in articles:
                        try:
                            post = self.extract_data(article= a ,stt=stt, comments=comments, source_post_id= source_post_id, title=title, views=0)
                            push_kafka_update([PostForumz(**post)])  
                        except Exception as e:
                            print(e)
                            pass
                        stt += 1
            except:
                print(f"error {link_queue}")  

    def extract_data(self, article, stt, title , source_post_id , comments, views):
        now = datetime.datetime.now()
        time_crawl = int(now.timestamp())
        data = {}
        list_like = []
        share_link = []
        image_list = []
        # lấy id bài viết , author
        id = article['id']
        author = article['data-author']
        if stt == 0 :
            type_ = 'otofun post'
            source_id = ''
            comments = comments 
            views = views
        else: 
            type_ = 'otofun comment'
            source_id = source_post_id
            comments = 0
            views = 0
            title = ''
        # Lấy created_time , link
        message_divs = article.find_all('div', class_='message-attribution-main')
        for message_div in message_divs:
            links = message_div.find_all('a')
            for link in links:
                link_post = self.domain + link.get('href')
                txt_time = link.text.replace('\n','').replace('\t','')
                created_time = self.convert_to_timestamp(date_time_str=txt_time)

        share_link = []
        e_share_link= article.select('div.bbCodeBlock.bbCodeBlock--unfurl.js-unfurl.fauxBlockLink')
        for e_s in e_share_link:
            share_link.append(e_s['data-url'])
            e_s.decompose()

        # thông tin tác giả
        author_infor = article.select_one('a.avatar.avatar--m')
        author_id = f"otofun_{author_infor['data-user-id']}"
        author_link = self.domain + author_infor['href']
        avatar_img_element = author_infor.select_one('img')
        if avatar_img_element :            
            avatar = self.domain + avatar_img_element['src']
        else :
            avatar =""
        role = (article.select_one('h5.userTitle.message-userTitle')).get_text()
        
        blockquotes_to_remove = article.find_all('blockquote', class_='bbCodeBlock bbCodeBlock--expandable bbCodeBlock--quote js-expandWatch')
        for blockquote in blockquotes_to_remove:
            blockquote.decompose()
        # Nội dung bài viết
        content = article.select_one('div.bbWrapper').get_text()

        # lấy link ảnh có trong bài viết
        img_post_element = article.select_one('div.bbWrapper').select('img')
        for im in img_post_element :
            if '.gif' not in  im['src'] :
                image_list.append(im['src'])
        

        # Lấy link video

        videos = []
        try:
            media_wrapper = article.select_one('bbMediaWrapper')
            iframe = media_wrapper.select('iframe')
            for m in iframe:
                videos.append(m['src'])
            media_wrapper.decompose()
        except:
            pass
        # lấy link cảm xúc (nếu có)
        try:
            reactions_link = self.domain + (article.select_one('a.reactionsBar-link'))['href']
        except:
            reactions_link = None
            pass
        if reactions_link != None :
            list_like = self.get_reactions(url= reactions_link)
        data['type'] = type_
        data['id'] = id
        data['time_crawl'] = time_crawl
        data['link'] = link_post
        data['created_time'] = created_time
        data['author'] = author
        data['author_link'] = author_link
        data['author_id'] = author_id
        data['avatar'] = avatar
        data['domain'] =  self.domain
        data['role'] = role
        data['title'] = title
        data['content'] = content
        data['image_url'] = image_list
        data['out_links'] = share_link
        data['source_id'] = source_id
        data['comments'] = int(comments)
        data['view'] = int(views)
        data['like'] = len(list_like)
        data['list_like'] = list_like
        data['video'] = videos
        data['out_links'] = share_link
        return data

    
    def convert_to_timestamp(self,date_time_str):
        time_str, date_str = date_time_str.split()
        time_components = [int(x) for x in time_str.split(":")]
        time_obj = dt.time(hour=time_components[0], minute=time_components[1])
        date_components = [int(x) for x in date_str.split("/")]
        date_obj = dt.date(year=date_components[2], month=date_components[1], day=date_components[0])
        datetime_obj = dt.datetime.combine(date_obj, time_obj)
        hanoi_timezone = pytz.timezone('Asia/Ho_Chi_Minh')
        datetime_obj_hanoi = hanoi_timezone.localize(datetime_obj)
        timestamp = int(datetime_obj_hanoi.timestamp())
        return timestamp
    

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