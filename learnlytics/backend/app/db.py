"""One PostgreSQL connection per request. Commit on success, roll back on error.
All SQL uses %s placeholders, so user input is never pasted into a query."""
import os

import psycopg
from flask import g
from psycopg.rows import dict_row


def connect():
    url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/learnlytics")
    # prepare_threshold=None keeps pooled connections (e.g. Neon) happy.
    return psycopg.connect(url, row_factory=dict_row, prepare_threshold=None)


def conn():
    if "conn" not in g:
        g.conn = connect()
    return g.conn


def query(sql, params=None):
    return conn().execute(sql, params).fetchall()


def one(sql, params=None):
    return conn().execute(sql, params).fetchone()


def run(sql, params=None):
    return conn().execute(sql, params).rowcount


def init_app(app):
    @app.after_request
    def finish(response):
        if "conn" in g:
            g.conn.commit() if response.status_code < 400 else g.conn.rollback()
        return response

    @app.teardown_appcontext
    def close(_error):
        connection = g.pop("conn", None)
        if connection is not None:
            connection.close()
