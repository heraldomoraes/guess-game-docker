def post_request(worker, req, environ, resp):
    # Recycle the worker after psycopg2 detects a lost connection.
    if worker.wsgi.db.conn.closed:
        worker.alive = False
