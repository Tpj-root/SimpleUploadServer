# Fixed Simple HTTP File Server (Upgraded + Branded + Folder Support)
# Compatible with older Android browsers and Python 3.13+

import os
import sys
import time
import mimetypes
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import quote, urlparse, parse_qs
from html import escape as html_escape

# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------
SERVE_DIR = "uploads"        # folder to serve
PORT      = 8001             # 8000 = upload server, 8001 = download server
CHUNK_SIZE = 65536           # 64 KB per chunk

os.makedirs(SERVE_DIR, exist_ok=True)


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------
def human_size(n):
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024.0 or unit == "TB":
            return ("%d %s" % (int(n), unit)) if unit == "B" else ("%.2f %s" % (n, unit))
        n /= 1024.0


def format_date(ts):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(ts))


def safe_resolve(relpath):
    """
    Resolve a relative path safely within SERVE_DIR.
    Returns full OS path, or None if invalid / escapes SERVE_DIR.
    """
    base = os.path.realpath(SERVE_DIR)
    if not relpath:
        return base
    relpath = relpath.replace("\\", "/")
    parts = [p for p in relpath.split("/") if p and p != "."]
    if any(p == ".." for p in parts):
        return None
    full = os.path.join(base, *parts)
    try:
        real = os.path.realpath(full)
    except OSError:
        return None
    if real == base or real.startswith(base + os.sep):
        return real
    return None


def list_entries(relpath):
    """Return (folders, files) inside relpath.
    folders = list of names
    files   = list of (name, size, mtime)
    """
    full = safe_resolve(relpath)
    if full is None or not os.path.isdir(full):
        return [], []
    folders = []
    files = []
    try:
        for name in os.listdir(full):
            entry = os.path.join(full, name)
            if os.path.isdir(entry):
                folders.append(name)
            elif os.path.isfile(entry):
                try:
                    st = os.stat(entry)
                    files.append((name, st.st_size, st.st_mtime))
                except OSError:
                    pass
    except OSError:
        pass
    folders.sort()
    files.sort(key=lambda x: x[2], reverse=True)
    return folders, files


def safe_content_disposition(filename):
    clean = filename.replace('"', '_').replace('\\', '_')
    try:
        clean.encode("ascii")
        return 'attachment; filename="%s"' % clean
    except UnicodeEncodeError:
        base, ext = os.path.splitext(clean)
        return 'attachment; filename="download%s"' % ext


# ------------------------------------------------------------
# HTML page (replace-token style — safe with % and {} in CSS)
# ------------------------------------------------------------
def render_page(curdir):
    folders, files = list_entries(curdir)
    total_size = sum(f[1] for f in files)
    file_count = len(files)
    folder_count = len(folders)

    # ---- Breadcrumb ----
    parts = [p for p in curdir.split("/") if p]
    crumbs = ['<a class="crumb" href="/">Root</a>']
    acc = ""
    for p in parts:
        acc = (acc + "/" + p) if acc else p
        crumbs.append('<span class="crumb-sep">&raquo;</span>')
        crumbs.append(
            '<a class="crumb" href="/?dir=' + quote(acc, safe='/') + '">'
            + html_escape(p) + '</a>'
        )
    breadcrumb = '<div class="crumbs">' + ''.join(crumbs) + '</div>'

    # ---- Items ----
    items_parts = []

    # Parent link if not root
    if parts:
        parent = "/".join(parts[:-1])
        up_href = "/?dir=" + quote(parent, safe='/') if parent else "/"
        items_parts.append(
            '<div class="item item-folder">'
            '<div class="row-name">&#11014; .. (up one folder)</div>'
            '<a class="dl dl-open" href="' + up_href + '">Open</a>'
            '</div>'
        )

    # Folders first
    for name in folders:
        subpath = (curdir + "/" + name) if curdir else name
        safe_name = html_escape(name)
        url_name = quote(subpath, safe='/')
        items_parts.append(
            '<div class="item item-folder">'
            '<div class="row-name">&#128193; ' + safe_name + '</div>'
            '<div class="row-meta"><span class="meta-folder">Folder</span></div>'
            '<a class="dl dl-open" href="/?dir=' + url_name + '">Open</a>'
            '</div>'
        )

    # Files
    for name, size, mtime in files:
        subpath = (curdir + "/" + name) if curdir else name
        safe_name = html_escape(name)
        url_name = quote(subpath, safe='/')
        items_parts.append(
            '<div class="item">'
            '<div class="row-name">' + safe_name + '</div>'
            '<div class="row-meta">'
            '<span class="meta-size">' + human_size(size) + '</span>'
            '<span class="meta-sep">&middot;</span>'
            '<span class="meta-date">' + format_date(mtime) + '</span>'
            '</div>'
            '<a class="dl" href="/download?file=' + url_name + '">'
            '&#8681; Download'
            '</a>'
            '</div>'
        )

    if not items_parts:
        items_html = (
            '<div class="empty">'
            '<div class="empty-icon">&#128193;</div>'
            '<div class="empty-text">This folder is empty.</div>'
            '</div>'
        )
    else:
        items_html = ''.join(items_parts)

    html = """<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>File Download - K.M.S Key Works</title>
<style>
  * { box-sizing: border-box; }
  body {
    font-family: Arial, Helvetica, sans-serif;
    margin: 0; padding: 0;
    background: #eef3f8;
    color: #222;
  }
  .header {
    background: #0b3d91;
    background: linear-gradient(135deg, #0b3d91 0%, #1565c0 100%);
    color: #ffffff;
    padding: 18px 14px;
    text-align: center;
    border-bottom: 4px solid #f9a825;
  }
  .header h1 {
    margin: 0 0 8px 0;
    font-size: 18px;
    line-height: 1.35;
    font-weight: bold;
  }
  .header .sub {
    font-size: 13px;
    color: #ffe082;
    margin: 0;
  }
  .card {
    background: #ffffff;
    margin: 14px 12px;
    padding: 14px;
    border-radius: 8px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.12);
  }
  .brand-title {
    color: #0b3d91;
    font-size: 15px;
    font-weight: bold;
    margin: 0 0 8px 0;
    border-left: 5px solid #f9a825;
    padding-left: 8px;
  }
  .brand-line {
    font-size: 12px;
    line-height: 1.55;
    color: #333;
    margin: 4px 0;
  }
  .brand-line b { color: #0b3d91; }
  .loc a {
    color: #1565c0;
    text-decoration: none;
    word-break: break-all;
    font-size: 12px;
  }
  .crumbs {
    background: #f5f7fa;
    border: 1px solid #dde4ec;
    border-radius: 6px;
    padding: 8px 12px;
    margin: 0 12px 10px 12px;
    font-size: 13px;
    word-break: break-all;
  }
  .crumb {
    color: #1565c0;
    text-decoration: none;
    font-weight: bold;
  }
  .crumb-sep {
    color: #90a4ae;
    margin: 0 6px;
  }
  .stats {
    background: #e3f2fd;
    border: 1px solid #90caf9;
    border-radius: 6px;
    padding: 10px 12px;
    margin: 0 12px 12px 12px;
    text-align: center;
    font-size: 13px;
    color: #0b3d91;
    font-weight: bold;
  }
  .stats .num {
    color: #1565c0;
    font-size: 16px;
  }
  .item {
    background: #ffffff;
    margin: 10px 12px;
    padding: 12px 14px;
    border-radius: 8px;
    border-left: 5px solid #1565c0;
    box-shadow: 0 1px 3px rgba(0,0,0,0.12);
  }
  .item-folder {
    border-left: 5px solid #f9a825;
    background: #fffdf5;
  }
  .row-name {
    font-size: 15px;
    font-weight: bold;
    color: #0b3d91;
    word-break: break-all;
    margin-bottom: 6px;
  }
  .row-meta {
    font-size: 12px;
    color: #666;
    margin-bottom: 10px;
  }
  .meta-size { color: #2e7d32; font-weight: bold; }
  .meta-sep  { color: #999; margin: 0 5px; }
  .meta-date { color: #666; }
  .meta-folder {
    color: #b26a00;
    font-weight: bold;
    font-size: 12px;
  }
  .dl {
    display: inline-block;
    padding: 10px 20px;
    background: #2e7d32;
    color: #ffffff;
    text-decoration: none;
    border-radius: 6px;
    font-weight: bold;
    font-size: 14px;
  }
  .dl:active { background: #1b5e20; }
  .dl-open {
    background: #f9a825;
    color: #0b3d91;
  }
  .dl-open:active { background: #b26a00; }
  .empty {
    text-align: center;
    padding: 40px 20px;
    color: #78909c;
  }
  .empty-icon { font-size: 40px; margin-bottom: 10px; }
  .empty-text { font-size: 14px; }
  .footer {
    text-align: center;
    font-size: 11px;
    color: #78909c;
    padding: 10px 8px 20px 8px;
  }
  .footer a { color: #1565c0; text-decoration: none; }
</style>
</head>
<body>

<div class="header">
  <h1>File Download Server<br>for Autel / Xhorse Key Tool &larr; Laptop</h1>
  <p class="sub">Browse &amp; download received files</p>
</div>

<div class="card">
  <p class="brand-title">Developed By</p>
  <p class="brand-line"><b>K.M.S Key Works</b> &mdash; Tiruchirappalli</p>
  <p class="brand-line"><b>Address:</b><br>
    No. 9/77, Malar Complex, Williams Rd,<br>
    opposite TAB Complex, Otha Kadai,<br>
    Cantonment, Tiruchirappalli, Tamil Nadu 620001<br>
    Mob: 9942212068 - 9363012068
  </p>
  <p class="brand-line loc"><b>Location:</b><br>
    <a href="https://share.google/3ijpm4Z098V3fwRJi" target="_blank" rel="noopener">
      https://share.google/3ijpm4Z098V3fwRJi
    </a>
  </p>
</div>

__CRUMBS__

<div class="stats">
  <span class="num">__COUNT__</span> file(s) &nbsp;&middot;&nbsp;
  <span class="num">__FOLDERS__</span> folder(s) &nbsp;&middot;&nbsp;
  Total size: <span class="num">__SIZE__</span>
</div>

__ITEMS__

<div class="footer">
  &copy; K.M.S Key Works &mdash; Tiruchirappalli<br>
  <a href="/">&#8635; Refresh list</a>
</div>

</body>
</html>"""

    html = html.replace("__CRUMBS__", breadcrumb)
    html = html.replace("__COUNT__", str(file_count))
    html = html.replace("__FOLDERS__", str(folder_count))
    html = html.replace("__SIZE__", human_size(total_size))
    html = html.replace("__ITEMS__", items_html)
    return html.encode("utf-8")


# ------------------------------------------------------------
# Request handler
# ------------------------------------------------------------
class FileHandler(BaseHTTPRequestHandler):

    def log_message(self, fmt, *args):
        pass

    # -------------------- GET --------------------
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/" or path == "":
            curdir = qs.get("dir", [""])[0]
            self._serve_listing(curdir)
        elif path == "/download":
            relpath = qs.get("file", [""])[0]
            if not relpath:
                self.send_error(400, "No file specified")
                return
            self._serve_file(relpath)
        else:
            self.send_error(404, "Not found")

    # -------------------- HEAD --------------------
    def do_HEAD(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/" or path == "":
            curdir = qs.get("dir", [""])[0]
            page = render_page(curdir)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
        elif path == "/download":
            relpath = qs.get("file", [""])[0]
            if not relpath:
                self.send_error(400)
                return
            full = safe_resolve(relpath)
            if full is None or not os.path.isfile(full):
                self.send_error(404)
                return
            try:
                size = os.path.getsize(full)
            except OSError:
                self.send_error(500)
                return
            filename = os.path.basename(full)
            ctype = mimetypes.guess_type(filename)[0] or "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(size))
            self.send_header("Content-Disposition", safe_content_disposition(filename))
            self.end_headers()
        else:
            self.send_error(404)

    # -------------------- Listing --------------------
    def _serve_listing(self, curdir):
        page = render_page(curdir)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    # -------------------- File download --------------------
    def _serve_file(self, relpath):
        full = safe_resolve(relpath)
        if full is None or not os.path.isfile(full):
            self.send_error(404, "File not found")
            return

        filename = os.path.basename(full)
        try:
            size = os.path.getsize(full)
        except OSError:
            self.send_error(500, "Cannot read file")
            return

        ctype = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        client = self.client_address[0]
        started = time.time()
        rel_show = relpath.replace("\\", "/")

        print("\n========== DOWNLOAD START ==========")
        print("File    : %s" % rel_show)
        print("Size    : %s (%d bytes)" % (human_size(size), size))
        print("Client  : %s" % client)
        print("Date    : %s" % format_date(started))
        print("Type    : %s" % ctype)
        print("====================================")

        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(size))
        self.send_header("Content-Disposition", safe_content_disposition(filename))
        self.end_headers()

        sent = 0
        try:
            with open(full, "rb") as f:
                while True:
                    chunk = f.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    sent += len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            elapsed = time.time() - started
            print("========== DOWNLOAD CANCELLED =======")
            print("File    : %s" % rel_show)
            print("Sent    : %s (%d / %d bytes)"
                  % (human_size(sent), sent, size))
            print("Client  : %s" % client)
            print("Elapsed : %.2f s" % elapsed)
            print("=====================================")
            return

        elapsed = time.time() - started
        speed = (sent / elapsed) if elapsed > 0 else 0.0

        print("========== DOWNLOAD COMPLETE =========")
        print("File    : %s" % rel_show)
        print("Sent    : %s (%d / %d bytes)"
              % (human_size(sent), sent, size))
        print("Client  : %s" % client)
        print("Elapsed : %.2f s" % elapsed)
        print("Speed   : %s/s" % human_size(speed))
        print("Status  : OK")
        print("======================================\n")


# ------------------------------------------------------------
# Main
# ------------------------------------------------------------
if __name__ == "__main__":

    server = HTTPServer(("0.0.0.0", PORT), FileHandler)

    print("====================================")
    print(" Simple HTTP File Download Server")
    print(" Developed by: K.M.S Key Works")
    print(" Tiruchirappalli, Tamil Nadu")
    print("====================================")
    print("Server running on port %d" % PORT)
    print("Serving folder:", os.path.abspath(SERVE_DIR))
    print("====================================")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped")
    finally:
        server.server_close()