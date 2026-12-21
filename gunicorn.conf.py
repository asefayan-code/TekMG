# Photo and video uploads take longer than gunicorn's 30-second default, and RepairShopr
# downloads each file from us while the upload request is still open, so use threads.
worker_class = "gthread"
threads = 8
timeout = 180
