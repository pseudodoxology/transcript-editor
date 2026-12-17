"""Local server for the transcript editor.

    python server.py EPISODE_DIR [PORT]

EPISODE_DIR holds preview.wav, peaks.bin, meta.json, words.json (from prep.py);
your edits are saved there as edits.json (the previous save is kept as edits.prev.json).
Open http://127.0.0.1:8790/ in Chrome.
"""
import sys, os, json, shutil, re, threading
LOCK = threading.Lock()
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

EP = os.path.abspath(sys.argv[1])
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8790
HERE = os.path.dirname(os.path.abspath(__file__))
FILES = {'preview.wav': 'audio/wav', 'peaks.bin': 'application/octet-stream',
         'meta.json': 'application/json', 'words.json': 'application/json'}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_bytes(self, body, ctype, code=200):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        p = self.path.split('?')[0]
        if p in ('/', '/index.html'):
            return self.send_bytes(open(os.path.join(HERE, 'index.html'), 'rb').read(), 'text/html; charset=utf-8')
        if p == '/api/edits':
            f = os.path.join(EP, 'edits.json')
            body = open(f, 'rb').read() if os.path.exists(f) else b'{"cuts":[],"notes":[]}'
            return self.send_bytes(body, 'application/json')
        name = p.lstrip('/')
        if name not in FILES:
            return self.send_bytes(b'not found', 'text/plain', 404)
        f = os.path.join(EP, name)
        size = os.path.getsize(f)
        rng = self.headers.get('Range')
        a, b = 0, size - 1
        m = re.match(r'bytes=(\d*)-(\d*)', rng or '')
        if m:
            if m.group(1):
                a = int(m.group(1))
                if m.group(2):
                    b = min(int(m.group(2)), size - 1)
            else:
                a = size - int(m.group(2))
            self.send_response(206)
            self.send_header('Content-Range', f'bytes {a}-{b}/{size}')
        else:
            self.send_response(200)
        self.send_header('Content-Type', FILES[name])
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(b - a + 1))
        self.end_headers()
        try:
            with open(f, 'rb') as fh:
                fh.seek(a)
                left = b - a + 1
                while left > 0:
                    chunk = fh.read(min(1 << 20, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
            pass

    def do_POST(self):
        if self.path != '/api/edits':
            return self.send_bytes(b'not found', 'text/plain', 404)
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        data = json.loads(body)
        with LOCK:
            return self.save(data)

    def save(self, data):
        f = os.path.join(EP, 'edits.json')
        cur = json.load(open(f, encoding='utf-8')).get('rev', 0) if os.path.exists(f) else 0
        if data.get('rev', 0) != cur:   # saved from a tab that has not seen the latest edits
            return self.send_bytes(json.dumps({'ok': False, 'rev': cur}).encode(), 'application/json', 409)
        data['rev'] = cur + 1
        if os.path.exists(f):
            shutil.copy(f, os.path.join(EP, 'edits.prev.json'))
        tmp = f + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            json.dump(data, fh, indent=1, ensure_ascii=False)
        os.replace(tmp, f)
        self.send_bytes(json.dumps({'ok': True, 'rev': data['rev']}).encode(), 'application/json')


print(f'Transcript editor: http://127.0.0.1:{PORT}/   (episode: {EP})')
ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
