"""Relnora: a dependency-free, local SQLite workspace."""
from contextlib import contextmanager
import argparse
import json
import sqlite3
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / 'data' / 'studio.sqlite'

@contextmanager
def connect():
    con = sqlite3.connect(DB, timeout=5)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA foreign_keys=ON')
    try:
        with con:
            yield con
    finally:
        con.close()

def initialize():
    DB.parent.mkdir(exist_ok=True)
    with connect() as con:
        con.executescript('''
        CREATE TABLE IF NOT EXISTS customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE, city TEXT);
        CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT, price REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id), ordered_at TEXT NOT NULL, status TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS order_items (id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id), product_id INTEGER NOT NULL REFERENCES products(id), quantity INTEGER NOT NULL);
        ''')
        if not con.execute('SELECT COUNT(*) FROM customers').fetchone()[0]:
            con.executemany('INSERT INTO customers VALUES (?,?,?,?)', [(1,'Amelia Chen','amelia@example.com','San Francisco'),(2,'Noah Williams','noah@example.com','London'),(3,'Sofia Patel','sofia@example.com','Singapore'),(4,'Oliver Garcia','oliver@example.com','Barcelona')])
            con.executemany('INSERT INTO products VALUES (?,?,?,?)', [(1,'Studio headphones','Audio',149.0),(2,'Mechanical keyboard','Accessories',119.0),(3,'Desk lamp','Workspace',69.0),(4,'USB-C hub','Accessories',49.0)])
            con.executemany('INSERT INTO orders VALUES (?,?,?,?)', [(1001,1,'2026-12-18','completed'),(1002,2,'2026-12-19','completed'),(1003,3,'2026-12-20','processing'),(1004,1,'2026-12-21','completed'),(1005,4,'2026-12-22','pending')])
            con.executemany('INSERT INTO order_items VALUES (?,?,?,?)', [(1,1001,1,1),(2,1001,4,2),(3,1002,2,1),(4,1003,3,2),(5,1004,2,1),(6,1005,1,1)])

def quote(name):
    if not isinstance(name, str) or not name.strip() or len(name)>100 or '\x00' in name:
        raise ValueError('Names must contain 1–100 characters.')
    return '"' + name.replace('"','""') + '"'

def schema():
    with connect() as con:
        tables=[]
        for row in con.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
            name=row['name']
            tables.append(dict(name=name, sql=row['sql'], columns=[dict(c) for c in con.execute(f'PRAGMA table_info({quote(name)})')], foreignKeys=[dict(c) for c in con.execute(f'PRAGMA foreign_key_list({quote(name)})')], count=con.execute(f'SELECT COUNT(*) FROM {quote(name)}').fetchone()[0]))
        return tables

def query(sql):
    if not sql.strip():
        raise ValueError('Enter a SQL statement first.')
    start=time.perf_counter()
    with connect() as con:
        deadline=time.monotonic()+5
        con.set_progress_handler(lambda: int(time.monotonic()>deadline),1000)
        cur=con.execute(sql)
        columns=[c[0] for c in cur.description] if cur.description else []
        rows=cur.fetchmany(1001) if columns else []
        return dict(columns=columns,rows=[list(r) for r in rows[:1000]],truncated=len(rows)>1000,affected=max(cur.rowcount,0),elapsed=round((time.perf_counter()-start)*1000,2))

def create_table(body):
    name=body.get('name','')
    columns=body.get('columns',[])
    if not columns or len(columns)>50:
        raise ValueError('Add between 1 and 50 columns.')
    definitions=[]
    for col in columns:
        kind=col.get('type','TEXT')
        if kind not in ['INTEGER','TEXT','REAL','BLOB','NUMERIC']:
            raise ValueError('Unsupported column type.')
        definition=f'{quote(col.get("name", ""))} {kind}'
        if col.get('primary'): definition+=' PRIMARY KEY'
        if col.get('required'): definition+=' NOT NULL'
        ref=col.get('reference')
        if ref:
            known={t['name']:t for t in schema()}
            if ref.get('table') not in known or ref.get('column') not in [c['name'] for c in known[ref['table']]['columns'] if c['pk']]:
                raise ValueError('Choose an existing primary key as the relationship target.')
            definition+=f' REFERENCES {quote(ref["table"])}({quote(ref["column"])})'
        definitions.append(definition)
    ddl=f'CREATE TABLE {quote(name)} (\n  '+',\n  '.join(definitions)+'\n)'
    with connect() as con: con.execute(ddl)
    return {'sql':ddl}

class Handler(BaseHTTPRequestHandler):
    def send_json(self,status,data):
        payload=json.dumps(data).encode()
        self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(payload))); self.end_headers(); self.wfile.write(payload)
    def do_GET(self):
        if self.path=='/api/schema':
            try: self.send_json(200,{'tables':schema(),'database':DB.name})
            except Exception as e: self.send_json(400,{'error':str(e)})
            return
        paths={'/':'index.html','/app.js':'app.js','/style.css':'style.css'}
        file=paths.get(self.path.split('?')[0])
        if not file: self.send_error(404); return
        payload=(ROOT/'static'/file).read_bytes()
        self.send_response(200); self.send_header('Content-Type',{'html':'text/html','js':'text/javascript','css':'text/css'}[file.split('.')[-1]]); self.end_headers(); self.wfile.write(payload)
    def do_POST(self):
        # Mutations are same-origin only, preventing cross-site writes to the local service.
        origin=self.headers.get('Origin')
        if origin and origin != f'http://{self.headers.get("Host")}':
            self.send_json(403,{'error':'Cross-origin requests are disabled.'}); return
        try:
            size=int(self.headers.get('Content-Length',0))
            if size>100000: raise ValueError('Request too large.')
            body=json.loads(self.rfile.read(size))
            if self.path=='/api/query': result=query(body.get('sql',''))
            elif self.path=='/api/tables': result=create_table(body)
            else: self.send_error(404); return
            self.send_json(200,result)
        except Exception as e: self.send_json(400,{'error':str(e)})

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--port',type=int,default=8765); args=parser.parse_args()
    initialize()
    print(f'Relnora is running at http://127.0.0.1:{args.port}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()
