# Loaded automatically by `gunicorn app:app`.
# gthread lets one worker handle several requests at once, so a slow request or
# an image download doesn't block page loads.
workers = 2
threads = 4
worker_class = "gthread"
timeout = 60
keepalive = 5
