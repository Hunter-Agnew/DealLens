import os

from celery import Celery

from api import safe_extract

url = os.environ["REDIS_URL"]
app = Celery("deallens", broker=url, backend=url)
app.conf.update(
    result_expires=300,
    task_serializer="json",
    accept_content=["json"],
    task_time_limit=75,
)


@app.task
def run(text):
    return safe_extract(text)
