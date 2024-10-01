
from bs4 import BeautifulSoup
import datetime
from Browser import GET_HTML
from Browser import GET_HTML_REQUEST_Voz
from queue import Queue
from Post import PostForumz
from kafka_ncs_temp import push_kafka,push_kafka_update
import re
import time 

class BS4_Crawler :
    def __init__(self):
        self.link_queue = Queue()
        self.count = 0
    def get_link(self,url):
        domain = "voz.vn"
        today = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        midnight_timestamp = int(today.timestamp())
        current_time = time.time()
        time_20_minutes_ago = current_time - 20 * 60
        time_20_minutes_ago = int(datetime.datetime.fromtimestamp(time_20_minutes_ago).timestamp())
        path_crawled='crawled_link_voz.txt'
        with open(path_crawled, 'r') as file:
            lines = file.readlines()
        link_crawled=[line.strip() for line in lines]
        next_link=''
        
        while next_link!=None:
            gt = GET_HTML(url=url,domain=domain)
            html_content= gt.get_html()
            soup = BeautifulSoup(html_content, 'html.parser')
            self.count = self.count + 1 
            try:
                next_link_tag = soup.select('a.pageNav-jump.pageNav-jump--next')[0]
                next_link = next_link_tag['href']
                url = f"https://{domain}{next_link}"
            except Exception as e:
                print(e)
                next_link = None
                pass
            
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
                    test_href = f'https://{domain}{href}'
                    div_time_post = div_element.select_one('div.structItem-minor')
                    time_post = div_time_post.select_one('time')
                    time_post = int(time_post['data-time']) # thời gian đăng
                    div_time_react = div_time.select_one('time')
                    time_react = int(div_time_react['data-time']) # thời gian phản hồi                 
                    if test_href not in link_crawled and time_post >= midnight_timestamp  and time_react >= time_20_minutes_ago:
                        link = f'https://{domain}{href}|{comment}|{views}'
                        print(f'---------->>>>>>>>> Put {link} to Queue')
                        self.link_queue.put(f'{link}')
                        with open('crawled_link_voz.txt','a',encoding='utf8') as file:
                            file.write(f'https://{domain}{href}\n')
                            file.close()
                        current_hour = datetime.datetime.now().hour
                        if current_hour ==0:
                            with open('crawled_link_voz.txt','w',encoding='utf8') as file:
                                file.write(f'https://{domain}{href}\n')
                                file.close()
                    elif time_react < time_20_minutes_ago:
                            print("Đã lấy hết link bài mới trong 20 phut gan day trên VOZ")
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
    def get_reactions(self,url,domain):
        gt1 = GET_HTML(url=url,domain=domain)
        html_content = gt1.get_html()
        list_like = []
        list_angry = []
        list_haha = []
        list_love = []
        list_wow = []
        soup = BeautifulSoup(html_content, 'html.parser')
        reaction_row = soup.select('li.block-row.block-row--separated')
        for r in reaction_row:
            data = {}
            list_like = []
            list_angry = []
            # Lấy avatar, link, id, name
            author_information = r.select_one('a.avatar.avatar--s')
            author_id = author_information['data-user-id']
            author_link = 'https://voz.vn' + author_information['href']
            try:
                avatar = author_information.select_one('img')['src']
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
                location_link = 'https://voz.vn/' +  presentation['href']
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
        return list_like, list_angry

    def extract_post(self,a,soup,timestamp,source_id_post,title,comments,views,domain,dem):
        
        data = {}
        list_like = []
        list_angry = []
        id = a['id']
        author = a['data-author']
        try:
            itemtype = a['itemtype']
        except:
            itemtype = None
            pass
        if itemtype:
            object_type = 'voz comment'
            title = ''
            source_id = source_id_post
            comments = 0
            views = 0
            try:
                blockquote = a.select('blockquote.bbCodeBlock.bbCodeBlock--expandable.bbCodeBlock--quote.js-expandWatch')
                for b in blockquote:
                    b.decompose()
            except:
                pass
        else:
            object_type = 'voz post'
            source_id = ''            

        # Xóa nút mở rộng
        expandLink_button = soup.select('div.bbCodeBlock-expandLink.js-expandLink')
        for ex in expandLink_button :
            ex.decompose()
        share_link = []
        e_share_link= soup.select('div.bbCodeBlock.bbCodeBlock--unfurl.js-unfurl.fauxBlockLink')
        for e_s in e_share_link:
            share_link.append(e_s['data-url'])
            e_s.decompose()

        # Lấy link ảnh sau đó xóa thẻ ảnh ( loại bỏ chú thích ảnh )
        arr_image_link = []
        # try:
        #     e_image_link=a.select('img.bbImage')
        #     for e in e_image_link:
        #         image_link = e['data-url']
        #         arr_image_link.append(image_link)
        #         e.decompose()
        # except:
        #     pass 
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
        # Lấy thời gian đăng bài
        
        created_time = int(a.select_one('time.u-dt')['data-time'])
        
        # Lấy link bài post
        li = a.select_one('li.u-concealed')
        link_post = 'https://voz.vn'+ li.select_one('a')['href']
        
        
        # Lấy nội dung post
        content= a.select("div.bbWrapper")[0].get_text().replace('\n\n\n\n','')
        
        # Lấy link và id tác giả
        author_information = a.select('a.avatar.avatar--m')
        author_link = 'https://voz.vn'+ author_information[0]['href']
        author_id = f"voz_{str(author_information[0]['data-user-id'])}"
        # Lấy link avatar tác giả
        try:
            author_avatar = author_information[0].select_one('img')['src']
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
            reactions_link = 'https://voz.vn/' + a.select_one('a.reactionsBar-link')['href']
        except:
            reactions_link = None
            pass
        if reactions_link is not None :
            (list_like, list_angry) = self.get_reactions (url=reactions_link,domain=domain)
        # POST
        data['type'] = object_type
        data['id'] = id
        data['time_crawl'] = timestamp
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
        data['comment'] = int(comments)
        data['view'] = int(views)
        data['like'] = len(list_like)
        data['list_like'] = list_like
        data['angry'] = len(list_angry)
        data['list_angry'] = list_angry
        data['video'] = videos

        return data


    def crawl_post(self):
            # Timestamp lấy bài
            now = datetime.datetime.now()
            timestamp = int(now.timestamp())
            while not self.link_queue.empty():
                try:
                    domain='voz.vn'
                    combine_link = self.link_queue.get()
                    split_link = str(combine_link).split('|')
                    link = split_link[0].replace('https://voz.vn','').replace('unread','')
                    orginal_link = link
                    comments = split_link[1]
                    views = split_link[2]
                    next_page = 'true'
                    print(f"Crawl all data of all pages from Voz {combine_link}")
                    while next_page != None:
                        get_html = GET_HTML(domain=domain,url=link)
                        html_content = get_html.get_html()
                        self.count = self.count + 1
                        soup = BeautifulSoup(html_content, 'html.parser')
                        try:
                            next_page = 'https://voz.vn' + soup.select_one('a.pageNav-jump.pageNav-jump--next')['href']
                            link = next_page
                        except:
                            next_page = None
                        title = soup.select(".p-title-value")[0].get_text()
                        articles = soup.select('article.message.message--post.js-post.js-inlineModContainer')
                        source_id_post = articles[0]['id'] 
                        dem = 0
                        for a in articles:
                            try: 
                                post= self.extract_post(a=a,soup=soup,source_id_post=source_id_post,timestamp=timestamp,title=title,comments=comments,views=views,domain = domain,dem=dem)
                                if dem == 0:
                                    push_kafka([PostForumz(**post)])  
                                else:
                                    push_kafka_update([PostForumz(**post)])  
                                dem=dem+1                          
                            except Exception as e:
                                print(e)
                                continue
                except:
                    continue
    def crawl_post_update(self,link):
            # Timestamp lấy bài
            now = datetime.datetime.now()
            timestamp = int(now.timestamp())
            domain='voz.vn'
            link = link
            next_page = 'true'
            while next_page != None:
                get_html = GET_HTML_REQUEST_Voz(link)
                html_content = get_html.get_html()
                self.count = self.count + 1
                soup = BeautifulSoup(html_content, 'html.parser')
                try:
                    next_page = 'https://voz.vn' + soup.select_one('a.pageNav-jump.pageNav-jump--next')['href']
                    link = next_page
                except:
                    next_page = None
                title = soup.select(".p-title-value")[0].get_text()
                articles = soup.select('article.message.message--post.js-post.js-inlineModContainer')
                comments = len(articles)
                try:
                    source_id_post = articles[0]['id'] 
                    for a in articles:
                        try:
                            post= self.extract_post(a=a,soup=soup,source_id_post=source_id_post,timestamp=timestamp,title=title,comments=comments,views=int(0),domain = domain)
                            push_kafka_update([PostForumz(**post)])                             
                        except Exception as e:
                            print(e)
                            continue
                except:
                    pass
    def count_dem(self):
        print("==========================================================")
        print(f"số lượng request đến voz{int(self.count)}")
                