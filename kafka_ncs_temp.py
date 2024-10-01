import pickle
from kafka import KafkaProducer
import datetime
from dotenv import load_dotenv
import os
import time
load_dotenv()
kafka_address = os.getenv("KAFKA_HOST")
topic_raw = os.getenv("TOPIC_RAW")
topic_update = os.getenv("TOPIC_UPDATE")
kafka_port = os.getenv("KAFKA_PORT")
try:
    producer = KafkaProducer(bootstrap_servers=[f"{kafka_address}:{kafka_port}"])
except:
    print(f"{datetime.datetime.now()} ERROR: Không thể kết nối đến KAFKA")
    time.sleep(10)
    import subprocess
    results = subprocess.Popen(['python', 'main.py'])


def push_kafka(posts):
    if posts:
        bytes_obj = pickle.dumps([ob.__dict__ for ob in posts])
        producer.send(f'{topic_raw}', bytes_obj)
        print(f"{datetime.datetime.now()} ===========>>> Đẩy 1 object vào kafka")
        return 1
    else:
        return 0
def push_kafka_update(posts):
    if posts:
        bytes_obj = pickle.dumps([ob.__dict__ for ob in posts])
        producer.send(f'{topic_update}', bytes_obj)
        print(f"{datetime.datetime.now()} ===========>>> Đẩy 1 object vào kafka comment và update")
        return 1
    else:
        return 0


class GeneratorPost:
    def __init__(self, target, args: list = []) -> None:
        self.target = target
        self.args = args

    def run(self):
        for posts in self.target(*self.args):
            print(f"số bài post group đẩy qua kafka là {len(posts)}")
            push_kafka(posts=posts)

    def get_posts(self, list_posts: list):
        for posts in self.target(*self.args):
            print(f"số bài posts là {len(posts)}")
            list_posts.extend(posts)
            push_kafka(posts=posts)
            # for post in posts:
            #     write_log_post(post)
