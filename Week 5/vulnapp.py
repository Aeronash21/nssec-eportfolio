# vulnapp.py
# a deliberately vulnerable flask page for the scan
# only ever listens on 127.0.0.1
import sqlite3
import sys

from flask import Flask, request
from markupsafe import escape

pageTemplate = '''<!doctype html>
<html>
<head><title>week 5 test shop</title></head>
<body>
<h1>week 5 test shop ({mode})</h1>
<form action="/search"><input name="q"><button>search</button></form>
<form action="/product"><input name="id"><button>look up product</button></form>
{body}
</body>
</html>'''


def makeDatabase():
    db = sqlite3.connect(':memory:', check_same_thread=False)
    db.execute('create table products (id integer primary key, name text, price real)')
    db.executemany('insert into products (name, price) values (?, ?)',
                   [('kettle', 24.99), ('toaster', 19.50), ('blender', 49.00)])
    db.commit()
    return db


def createApp(fixed=False):
    app = Flask(__name__)
    db = makeDatabase()
    mode = 'fixed' if fixed else 'vulnerable'

    def page(body, status=200):
        return pageTemplate.format(mode=mode, body=body), status

    @app.route('/')
    def index():
        return page('<p>use the forms above</p>')

    # reflected xss: the search term is echoed back into the page
    @app.route('/search')
    def search():
        q = request.args.get('q', '')
        if fixed:
            shown = escape(q)  # html-encode for the html body context: < becomes &lt;
        else:
            shown = q  # vulnerable: raw input goes straight into the html
        return page(f'<p>results for: {shown}</p><p>no products found</p>')

    # sql injection: the id is used in a database query
    @app.route('/product')
    def product():
        productId = request.args.get('id', '')
        if fixed:
            if not productId.isdigit():
                return page('<p>product id must be a number</p>', 400)  # validation, defence in depth
            # parameterised query: the id is sent as data, never as part of the sql
            row = db.execute('select name, price from products where id = ?', (productId,)).fetchone()
        else:
            try:
                # vulnerable: input pasted straight into the sql string
                row = db.execute(f'select name, price from products where id = {productId}').fetchone()
            except sqlite3.Error as err:
                # vulnerable: leaks the database error, like many real apps
                return page(f'<p>{type(err).__module__}.{type(err).__name__}: {escape(str(err))}</p>', 500)
        if row is None:
            return page('<p>no such product</p>', 404)
        return page(f'<p>{escape(row[0])}: £{row[1]:.2f}</p>')

    # fixed version also sends security headers (defence in depth, not the main fix)
    @app.after_request
    def addHeaders(response):
        if fixed:
            response.headers['Content-Security-Policy'] = "default-src 'self'; frame-ancestors 'none'"
            response.headers['X-Content-Type-Options'] = 'nosniff'
            response.headers['X-Frame-Options'] = 'DENY'
            response.headers['Referrer-Policy'] = 'no-referrer'
        return response

    return app


if __name__ == '__main__':
    fixedMode = '--fixed' in sys.argv
    # 127.0.0.1 only, port 8000 (5000 is taken by airplay on macos), debug off
    createApp(fixedMode).run(host='127.0.0.1', port=8000, debug=False)