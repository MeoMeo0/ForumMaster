import requests
import datetime
from queue import Queue
import dotenv
import os
dotenv.load_dotenv()
# Replace with your Elasticsearch endpoint URL
class UPDATE:
    def __init__(self):
        self.link_queue_update = Queue()
        self.elk_host = os.getenv('ELASTIC_HOST')
        self.elk_port = os.getenv('ELASTIC_PORT') 
        self.index = os.getenv('INDEX')
    def link_update(self,days_start,days_end):
        es_url = f"http://{self.elk_host}:{self.elk_port}"
        index_name = self.index
        search_body = {
        "size": 10000,
        "query": {
            "bool": {
            "should": [
                {
                "bool": {
                    "must": [
                    {
                        "term": {
                        "type.keyword": "xamvn post"
                        }
                    },
                    {
                        "range": {
                        "created_time": {
                            "gte": days_start,
                            "lte": days_end,
                            "format": "yyyy-MM-dd'T'HH:mm:ss"
                        }
                        }
                    }
                    ]
                }
                },
                {
                "bool": {
                    "must": [
                    {
                        "term": {
                        "type.keyword": "voz post"
                        }
                    },
                    {
                        "range": {
                        "created_time": {
                            "gte": days_start,
                            "lte": days_end,
                            "format": "yyyy-MM-dd'T'HH:mm:ss"
                        }
                        }
                    }
                    ]
                }
                },
                {
                "bool": {
                    "must": [
                    {
                        "term": {
                        "type.keyword": "reddit post"
                        }
                    },
                    {
                        "range": {
                        "created_time": {
                            "gte": days_start,
                            "lte": days_end,
                            "format": "yyyy-MM-dd'T'HH:mm:ss"
                        }
                        }
                    }
                    ]
                }
                },
                {
                "bool": {
                    "must": [
                    {
                        "term": {
                        "type.keyword": "otofun post"
                        }
                    },
                    {
                        "range": {
                        "created_time": {
                            "gte": days_start,
                            "lte": days_end,
                            "format": "yyyy-MM-dd'T'HH:mm:ss"
                        }
                        }
                    }
                    ]
                }
                }
            ]
            }
        },
        "_source": ["link"]
        }

        response = requests.post(f"{es_url}/{index_name}/_search", json=search_body)
        if response.status_code == 200:
            # Extract links from the response
            data = response.json()
            links = [hit['_source']['link'] for hit in data['hits']['hits']]
            for link in links:
                self.link_queue_update.put(f"{link}")      
        else:
            print(f"Error: {response.status_code} - {response.text}")
        return self.link_queue_update
    
    def formatted_days(self,days_ago,format_string="%Y-%m-%dT%H:%M:%S"):
        oldsday = datetime.datetime.now() - datetime.timedelta(days=days_ago)
        start_of_yesterday = datetime.datetime(year=oldsday.year, month=oldsday.month, day=oldsday.day)
        # Định dạng thời điểm bắt đầu của ngày trước đó
        formatted_days = start_of_yesterday.strftime(format_string)
        return formatted_days # vd days_ago =0 sẽ trả về 0h:00 đầu ngày hôm nay
