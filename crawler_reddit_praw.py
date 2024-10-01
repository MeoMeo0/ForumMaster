from bs4 import BeautifulSoup
import datetime
import requests.auth
from Browser import GET_HTML_REQUEST
from queue import Queue
from Post import PostForumz
from kafka_ncs_temp import push_kafka,push_kafka_update
import re
import time 
import requests
from queue import Queue
import random
import praw
import html
import json
class Reddit_Crawl:    
    def __init__(self,json_file_path='dev_config.json'):
        self.link_queue = Queue()
        self.domain="https://www.reddit.com"
        self.json_file_path = json_file_path
        with open(self.json_file_path, 'r') as file:
            data = json.load(file)
        config = data[3]
        self.client_id = config.get('client_id', None)
        self.client_secret = config.get('client_secret', None)
        self.user_agent = config.get('user_agent', None)
        self.password = config.get('password', None)
        self.username = config.get('username', None)
        self.accessToken = None
        
    def get_link(self,url):
        while True:  
            request_ = GET_HTML_REQUEST(url)
            response = request_.get_html()
            soup = BeautifulSoup(response,"html.parser")
            list_link =[]
            day_start_time = int((datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)).timestamp())
            path_crawled='crawled_link_reddit.txt'
            with open(path_crawled, 'r',encoding="utf-8") as file:
                lines = file.readlines()
            reddit_link_crawled=[line.strip() for line in lines]
            articles = soup.select('article.w-full.m-0')
            faceplate = soup.find_all('faceplate-partial')
            for a in faceplate:
                try:
                    method = a['method']
                    if method=='GET':
                        src_next = a['src']
                        src_next = src_next.replace(';','&')
                        url=f"{self.domain}{src_next}"  
                except:
                    pass
            for article in articles:
                try: 
                    container_link = article.select_one('shreddit-post')
                    link_article = container_link['permalink']
                    link_article = 'https://www.reddit.com'+link_article
                    article_post_time = str(container_link['created-timestamp'])  
                    article_created_post_time = self.convert_timestamp(article_post_time)     
                    if article_created_post_time >= day_start_time and link_article not in reddit_link_crawled:
                        self.link_queue.put(f'{link_article}')
                        print(f'---------->>>>>>>>> Put {link_article} to Queue')
                        with open('crawled_link_reddit.txt','a',encoding='utf8') as file:
                            file.write(f'{link_article}\n')
                            file.close()
                        current_hour = datetime.datetime.now().hour
                        if current_hour ==0:
                            with open('crawled_link_reddit.txt','w',encoding='utf8') as file:
                                file.write(f'{link_article}\n')
                                file.close()
                    else:
                        print("Đã lấy hết link từ Reddit")
                        return 
                except:
                    print("Lỗi lấy link")
                    pass
                
                
                
    def get_all_link_in_groups(self):
        link_groups='group_reddit.txt'
        with open(link_groups, 'r',encoding="utf-8") as file:
            lines = file.readlines()
        list_link_group=[line.strip() for line in lines]
        # self.link_queue.put("https://www.reddit.com/r/TroChuyenLinhTinh/comments/1d2el2x/khảo_sát_quan_điểm_của_mọi_người_về_hình_tượng/")
        for link_group in list_link_group:
            self.get_link(link_group)
            
            
    def convert_timestamp(self,time):
        date_format = "%Y-%m-%dT%H:%M:%S.%f%z"
        convert_article_time = datetime.datetime.strptime(time, date_format)
        article_created_post_time = int(convert_article_time.timestamp())
        return article_created_post_time
    
    
    
    
    def text_post(self,element_post,data):
        try :
            text_elements = element_post.select_one('div.md.text-14')
            post_content = text_elements.get_text()
        except:
            post_content = ""
        pass
        try :
            element_links = text_elements.select('a.relative.pointer-events-auto.a')
            out_links = []
            for element_link in element_links:
                out_links.append(element_link['href'])
        except:
            out_links =[]
            pass
        image_url =[]
        try :
            element_images = text_elements.select('figure.rte-media')
            for element_image in element_images:
                image= element_image.select_one('faceplate-img')
                image_url.append(image['src'])
        except:
            image_url=[]
            pass
        data['content'] = post_content
        data['image_url'] = image_url
        data['videos'] = ""
        data['out_links'] = out_links
        data['is_share'] = 0
        data['link_share'] =""
        data['id_share']=""
        return data
        
        

    def article_cross_post(self,element_post,element_cross_post,post_has_content,data):
        try:
            if post_has_content is not None:
                text_elements = element_post.select_one('div.md.text-14')
                post_content = text_elements.get_text()
            else:
                post_content=""
        except:
            post_content=""
            pass
        link_share_cross = element_cross_post.select_one('a')['href']
        id_share = (link_share_cross.split('/'))[4]   
        data['content'] = post_content
        data['image_url']= ""
        data['videos'] = ""
        data['out_links'] = ""
        data['is_share'] = 1
        data['link_share'] =f"https://www.reddit.com/{link_share_cross}"
        data['id_share']=f"t3_{id_share}"
        return data
        
        
        
    def embed_link_post(self,a,element_post,post_has_content,data):
        if post_has_content:
            text_elements = element_post.select_one('div.md.text-14')
            post_content = text_elements.get_text()
        else:
            post_content=""
        image_url =[]
        link_image = a.select_one('img')['src']
        image_url.append(link_image)
        out_links = a['href']
        data['content'] = post_content
        data['image_url'] = image_url
        data['videos'] = ""
        data['out_links'] = out_links
        data['is_share'] = 0
        data['link_share'] =""
        data['id_share']=""
        return data
    #article_cross_post(element_cross_post,post_has_content,data)
    
    
    
    def media_post(self,element_post_,element_post_contains_frames,element_share,post_has_content,data):
        element_video = element_post_contains_frames.select_one('shreddit-async-loader[bundlename="media_player_loader"]')
        element_images = element_post_contains_frames.select_one('shreddit-async-loader[bundlename="gallery_carousel"]')
        element_embed = element_post_contains_frames.select_one('shreddit-async-loader[bundlename="embed"]')
        image_url=[]
        videos =""
        if element_video is not None:
            if post_has_content:
                text_elements = element_post_.select_one('div.md.text-14')
                post_content = text_elements.get_text()
            else:
                post_content=""
            videos = element_video.select_one('shreddit-player')['src']
            
        elif element_images is not None:
            if post_has_content:
                text_elements = element_post_.select_one('div.md.text-14')
                post_content = text_elements.get_text()
            else:
                post_content=""
            figures = element_images.find_all('figure',class_='h-full w-full m-0 z-10 flex items-center')
            for figure in figures:
                image_ = figure.find('img')
                try :
                    image = image_['src']
                    image_url.append(image)               
                except:
                    image = image_['data-lazy-src']
                    image_url.append(image)
                    pass
        elif element_embed is not None:
            if post_has_content:
                text_elements = element_post_.select_one('div.md.text-14')
                post_content = text_elements.get_text()
            else:
                post_content=""
            embed = element_embed.find('shreddit-embed')
            iframe_html = embed['html']
            youtube_link_search = re.search(r'src="([^"]+)"', iframe_html)
            if youtube_link_search:
                videos = youtube_link_search.group(1)
            else:
                videos = ""        
            
        else:
            if post_has_content:
                text_elements = element_post_.select_one('div.md.text-14')
                post_content = text_elements.get_text()
            else:
                post_content=""
            try:
                element_image = element_share.select('img')[0]
                
                image_url.append(element_image['src'])
            except:
                pass
        data['content'] = post_content
        data['image_url'] = image_url
        data['videos'] = videos
        data['out_links'] = []
        data['is_share'] = 0
        data['link_share'] =""
        data['id_share']=""
        return data
        
        
        
        
    def extract_post_reddit(self):
        while not self.link_queue.empty():
            url =self.link_queue.get()
            request_ = GET_HTML_REQUEST(url)
            response = request_.get_html()
            soup = BeautifulSoup(response,"html.parser")
            data ={}
            element_post = soup.select_one('shreddit-post.block')
            # Thông tin chủ post
            author_id = element_post['author-id']
            author = element_post['author']
            author_link = f"https://www.reddit.com/user/{author}/"
            avatar = element_post['icon']

            # Các thông tin thời gian cần lấy của post
            time_crawl = (datetime.datetime.now()).timestamp()
            time_created = element_post['created-timestamp']
            time_created = self.convert_timestamp(str(time_created))

            # Các Thông tin nội dung post
            id_post = element_post['id']
            element_title = soup.select_one('shreddit-title')
            conttent_title =element_title['title']
            num_comment = element_post['comment-count']
            score = element_post ['score']

            data['time_crawl'] = int(time_crawl)
            data['domain'] = "reddit.com"
            data['link'] = url
            data['type'] = 'reddit post'
            data['title'] = conttent_title
            data['id'] = id_post
            data['source_id'] = ''
            data['author_id'] = author_id
            data['author'] = author
            data['author_link'] = author_link
            data['avatar'] = avatar
            data['created_time'] = time_created
            data['comments'] = num_comment
            data['score'] = score

            # Các thông tin của post share,post nhúng link và post ảnh,video
            post_has_content_ = element_post.select_one('div.text-neutral-content')
            element_post_contains_frames_ = element_post.select_one('div.relative.overflow-hidden.pointer-cursor')
            try:
                element_share_ = element_post.find('div',class_='media-lightbox-img max-h-[100vw] h-full w-full object-contain overflow-hidden relative bg-black')
                a_ = element_share_.select_one('a')
                element_cross_post_ = element_post_contains_frames_.find('div',class_='crosspost-title m-0')
            except:
                pass
            if element_post_contains_frames_ is not None:
                if element_share_ is not None:
                    if element_cross_post_ is not None or a_ is None:
                        try:
                            post = self.media_post(element_post=element_post,element_post_contains_frames =element_post_contains_frames_,element_share=element_share_,post_has_content=post_has_content_,data=data)
                        except:
                            pass
                        try:
                            post =self.article_cross_post(element_post=element_post,element_cross_post =element_cross_post_ ,post_has_content=post_has_content_,data=data)
                        except:
                            pass
                    else:
                        post = self.embed_link_post(a=a_,element_post=element_post,post_has_content=post_has_content_,data=data)             
                else:
                    post = self.media_post(element_post_contains_frames=element_post_contains_frames_, element_share=element_share_, post_has_content=post_has_content_, data=data,element_post_=element_post)                
            else:
                post = self.text_post(element_post=element_post,data=data)
            print(f"{datetime.datetime.now()}  Crawl post from Reddit: {url}")
            push_kafka([PostForumz(**post)])
            reddit = self.getPraw()
            submission = reddit.submission(url=url) # (or some other submission id, found via https://www.reddit.com/r/test/comments/2zysz7/ayy/ - the thing after /comments/)
            self.getComments(submission)
            
            
    def extract_post_reddit_update(self,link_queue):
        url =link_queue
        request_ = GET_HTML_REQUEST(url)
        response = request_.get_html()
        soup = BeautifulSoup(response,"html.parser")
        data ={}
        element_post = soup.select_one('shreddit-post.block')
        # Thông tin chủ post
        author_id = element_post['author-id']
        author = element_post['author']
        author_link = f"https://www.reddit.com/user/{author}/"
        avatar = element_post['icon']

        # Các thông tin thời gian cần lấy của post
        time_crawl = (datetime.datetime.now()).timestamp()
        time_created = element_post['created-timestamp']
        time_created = self.convert_timestamp(str(time_created))

        # Các Thông tin nội dung post
        id_post = element_post['id']
        element_title = soup.select_one('shreddit-title')
        conttent_title =element_title['title']
        num_comment = element_post['comment-count']
        score = element_post ['score']

        data['time_crawl'] = int(time_crawl)
        data['domain'] = "reddit.com"
        data['link'] = url
        data['type'] = 'reddit post'
        data['title'] = conttent_title
        data['id'] = id_post
        data['source_id'] = ''
        data['author_id'] = author_id
        data['author'] = author
        data['author_link'] = author_link
        data['avatar'] = avatar
        data['created_time'] = time_created
        data['comments'] = num_comment
        data['score'] = score

        # Các thông tin của post share,post nhúng link và post ảnh,video
        post_has_content_ = element_post.select_one('div.text-neutral-content')
        element_post_contains_frames_ = element_post.select_one('div.relative.overflow-hidden.pointer-cursor')
        try:
            element_share_ = element_post.find('div',class_='media-lightbox-img max-h-[100vw] h-full w-full object-contain overflow-hidden relative bg-black')
            a_ = element_share_.select_one('a')
            element_cross_post_ = element_post_contains_frames_.find('div',class_='crosspost-title m-0')
        except:
            pass
        if element_post_contains_frames_ is not None:
            if element_share_ is not None:
                if element_cross_post_ is not None or a_ is None:
                    try:
                        post = self.media_post(element_post=element_post,element_post_contains_frames =element_post_contains_frames_,element_share=element_share_,post_has_content=post_has_content_,data=data)
                    except:
                        pass
                    try:
                        post =self.article_cross_post(element_post=element_post,element_cross_post =element_cross_post_ ,post_has_content=post_has_content_,data=data)
                    except:
                        pass
                else:
                    post = self.embed_link_post(a=a_,element_post=element_post,post_has_content=post_has_content_,data=data)             
            else:
                post = self.media_post(element_post_contains_frames=element_post_contains_frames_, element_share=element_share_, post_has_content=post_has_content_, data=data,element_post_=element_post)                
        else:
            post = self.text_post(element_post=element_post,data=data)
        print(f"{datetime.datetime.now()} : Crawl post {url}")
        push_kafka_update([PostForumz(**post)])
        with open('reddit.txt','a',encoding='utf8') as file:
            file.write(f'{post}\n')
            file.close()
        reddit = self.getPraw()
        submission = reddit.submission(url=url) # (or some other submission id, found via https://www.reddit.com/r/test/comments/2zysz7/ayy/ - the thing after /comments/)
        self.getComments(submission)


    def getPraw(self):
        return praw.Reddit(
            client_id='iWcTNuCsL4XC1IIv975zjw',
            client_secret='V3jkv2hSRP_YrRFyGzdeR34we8ZYIg',
            user_agent="huutu26's ai security responder v0.1",
            password='Ncs@2023',
            username='huutu26',)

    def getAccessToken(self):
        client_auth = requests.auth.HTTPBasicAuth(self.client_id, self.client_secret)
        post_data = {"grant_type": "password", "username": self.username, "password": self.password}
        headers = {"User-Agent": self.user_agent}
        response = requests.post("https://www.reddit.com/api/v1/access_token", auth=client_auth, data=post_data, headers=headers)
        return response.json()

    def makeRequest(self,apiUrl, useGet=True):
        self.accessToken =None
        if self.accessToken is None:
            self.accessToken = self.getAccessToken()
        headers = {"Authorization": "bearer "  + self.accessToken['access_token'], "User-Agent": self.user_agent}
        if useGet:
            response = requests.get(apiUrl, headers=headers)
        else:
            response = requests.post(apiUrl, headers=headers)
        time.sleep(1.1)
        responseJson = response.json()
        if 'error' in responseJson:
            if responseJson['error'] == 401:
                print ("Refreshing access token")
                time.sleep(1.1)
                accessToken = self.getAccessToken()
                headers = {"Authorization": "bearer "  + self.accessToken['access_token'], "User-Agent": self.user_agent}
                time.sleep(1.1)
                response = requests.get(apiUrl, headers=headers)
                responseJson = response.json()
        return responseJson

# Lấy tất cả comment trong 1 post 

    def getComments(self,submission):
        requestUrl = 'https://oauth.reddit.com/' + submission.subreddit.url + 'comments/article?&limit=1000&showmore=true&article=' + submission.id
        allData = self.makeRequest(requestUrl)
        comments = allData[1]
        curComments = comments['data']['children']
        resultComments = self.getCommentsHelper(curComments, submission.name, submission)

        return resultComments


    def expandCommentList(self,commentList, submission):
        curComments = commentList
        allComments = {}
        while True:
            thingsToExpand = []
            nextComments = []
            allParents = {}
            for comment in curComments:
                if comment['kind'] == "more":
                    thingsToExpand += comment['data']['children']
                else:
                    allComments[comment['data']['name']] = comment

            if len(thingsToExpand) == 0:
                curComments = []
            break

        for comment in curComments:
            allComments[comment['data']['name']] = comment

        return allComments.values()


    def lookForMore(self,comment):
        if comment['kind'] == "more":
            return True
        if not comment['data']['replies'] == "":
            for reply in comment['data']['replies']['data']['children']:
                if self.lookForMore(reply):
                    return True
        return False
    


    def getCommentsHelper(self,curComments, rootId, submission, parentId=""):
        allComments = self.expandCommentList(curComments, submission)

        commentMap = {}
        for comment in allComments:
            commentMap[comment['data']['name']] = comment

        allRootComments = []
        for comment in allComments:
            if comment['data']['author'] == '[deleted]':
                continue  
            if comment['data']['parent_id'] == rootId:
                allRootComments.append(comment)
            
        completedComments = []
        needMoreComments = []

        for comment in allRootComments:
            if comment['data']['author'] == '[deleted]':
                continue 

            if not comment['data']['replies'] == "" or comment['kind'] == 'more':
                hasMore = self.lookForMore(comment)

                if hasMore:
                    needMoreComments.append(comment)
                else:
                    replyComments = self.getCommentsHelper(comment['data']['replies']['data']['children'], comment['data']['name'], submission, parentId=f"{parentId}.{comment['data']['name']}" if parentId else comment['data']['name'])
                    comment['data']['replies']['data']['children'] = replyComments
                    data = self.extract_info(comment, parentId)
                    self.push_comment(data)
            else:
                data = self.extract_info(comment, parentId)
                self.push_comment(data)

        for comment in needMoreComments:
            requestUrl = 'https://oauth.reddit.com/' + submission.subreddit.url + 'comments/article?&limit=1000&showmore=true&article=' + submission.id + "&comment=" + comment['data']['id']
            allData = self.makeRequest(requestUrl)
            articleData = allData[0]
            comment = allData[1]['data']['children'][0]
            if comment['data']['author'] == '[deleted]':
                continue 
            if comment['data']['replies'] == "":
                data = self.extract_info(comment, parentId)
                self.push_comment(data)
            else:
                comments = comment['data']['replies']['data']['children']
                actualComments = self.getCommentsHelper(comments, comment['data']['name'], submission, parentId=f"{parentId}.{comment['data']['name']}" if parentId else comment['data']['name'])
                comment['data']['replies']['data']['children'] = actualComments
                data = self.extract_info(comment, parentId)
                self.push_comment(data)

        return completedComments


    def extract_info(self,comment,id_parent):
        data ={}
        out_links =[]
        data_ =comment['data']
        time_crawl = (datetime.datetime.now()).timestamp()
        encoded_html= data_['body_html']
        # Giải mã chuỗi HTML
        decoded_html = html.unescape(encoded_html)
        soup = BeautifulSoup(decoded_html, 'html.parser')
        a_tag = soup.find('a')
        href_value = a_tag['href'] if a_tag else None
        if href_value:
            out_links.append(href_value)
        random_number = random.randint(1, 7)
        link_avt = f"https://www.redditstatic.com/avatars/defaults/v2/avatar_default_{random_number}.png"
        try:
            data['time_crawl'] = int(time_crawl)
            data['domain'] = 'reddit.com'
            data['content'] = data_['body']
            data['type'] = 'reddit comment'
            data['link'] = f"https://www.reddit.com{data_['permalink']}"
            data['id'] = f"{id_parent}.{data_['name']}"
            data['source_id'] = data_['parent_id']
            data['author_id'] = data_['author_fullname']
            data['author'] = data_['author']
            data['author_link'] = f"https://www.reddit.com/user/{data_['author']}/"
            data['avatar'] = link_avt
            data['created_time'] = data_['created_utc']
            data['score'] = data_['score']
            data['out_links'] = out_links
        except:
            pass  
        return data  


    def push_comment(self,comment):
        print(f"{datetime.datetime.now()} : Crawl comment reddit ")
        push_kafka_update([PostForumz(**comment)])

