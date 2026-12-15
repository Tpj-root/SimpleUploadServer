# Fixed Simple HTTP Upload Server (Upgraded + Branded + Nice Success View)
# Compatible with older Android browsers and Python 3.13+

import os
import sys
import json
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from email.parser import BytesParser
from email.policy import default
from html import escape as html_escape

UPLOAD_DIR = "uploads"
CHUNK_SIZE = 65536          # 64 KB per read for progress updates

# ------------------------------------------------------------
# After-upload verification toggle
#   1 = enabled  (compare saved size vs received size)
#   0 = disabled (skip verification, always report success)
# ------------------------------------------------------------
ENABLE_VERIFY = 1

os.makedirs(UPLOAD_DIR, exist_ok=True)

IS_TTY = sys.stdout.isatty()


def human_size(n):
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024.0 or unit == "TB":
            return ("%d %s" % (int(n), unit)) if unit == "B" else ("%.2f %s" % (n, unit))
        n /= 1024.0


def draw_progress(done, total, start_time, width=30):
    """Print an ASCII progress bar on the current terminal line."""
    if total <= 0:
        return
    if not IS_TTY and done < total:
        return
    ratio = min(done / float(total), 1.0)
    filled = int(ratio * width)
    bar = "#" * filled + "-" * (width - filled)
    elapsed = time.time() - start_time
    speed = (done / elapsed) if elapsed > 0 else 0.0
    sys.stdout.write(
        "\r[%s] %5.1f%%  %s / %s  %s/s   "
        % (bar, ratio * 100.0, human_size(done),
           human_size(total), human_size(speed))
    )
    sys.stdout.flush()


# ---------------------------------------------------------------- Result pages (fallback for old browsers)
def success_page(filename, size, replaced):
    fn = html_escape(filename)
    sz = human_size(size)
    rp = ""
    if replaced > 0:
        rp = '<div class="size">Replaced previous: %s</div>' % human_size(replaced)
    return ("""<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Upload Successful</title>
<style>
  body { font-family: Arial, Helvetica, sans-serif; background: #eef3f8;
         margin: 0; padding: 20px; }
  .box { background: #ffffff; border-radius: 12px; padding: 26px 18px;
         text-align: center; box-shadow: 0 2px 8px rgba(0,0,0,0.15);
         max-width: 440px; margin: 0 auto; border-top: 6px solid #2e7d32; }
  .title { color: #2e7d32; font-size: 24px; font-weight: bold;
           margin: 0 0 18px 0; line-height: 1.3; }
  .file { color: #0b3d91; font-size: 17px; font-weight: bold;
          word-break: break-all; margin: 0 0 10px 0; }
  .size { color: #555; font-size: 14px; margin: 0 0 6px 0; }
  .btn { display: inline-block; margin-top: 18px; padding: 12px 26px;
         background: #2e7d32; color: #ffffff; text-decoration: none;
         border-radius: 8px; font-weight: bold; font-size: 15px; }
</style>
</head>
<body>
<div class="box">
  <div class="title">&#10004; Upload Successful!</div>
  <div class="file">%s</div>
  <div class="size">%s &middot; %d bytes</div>
  %s
  <a class="btn" href="/">Upload Another File</a>
</div>
</body>
</html>""" % (fn, sz, size, rp)).encode("utf-8")


def error_page(filename, expected, saved):
    fn = html_escape(filename)
    return ("""<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Upload Failed</title>
<style>
  body { font-family: Arial, Helvetica, sans-serif; background: #eef3f8;
         margin: 0; padding: 20px; }
  .box { background: #ffffff; border-radius: 12px; padding: 26px 18px;
         text-align: center; box-shadow: 0 2px 8px rgba(0,0,0,0.15);
         max-width: 440px; margin: 0 auto; border-top: 6px solid #c62828; }
  .title { color: #c62828; font-size: 22px; font-weight: bold;
           margin: 0 0 16px 0; }
  .file { color: #0b3d91; font-size: 16px; font-weight: bold;
          word-break: break-all; margin: 0 0 10px 0; }
  .size { color: #555; font-size: 14px; margin: 0 0 6px 0; }
  .btn { display: inline-block; margin-top: 18px; padding: 12px 26px;
         background: #c62828; color: #ffffff; text-decoration: none;
         border-radius: 8px; font-weight: bold; font-size: 15px; }
</style>
</head>
<body>
<div class="box">
  <div class="title">&#10008; Upload Failed</div>
  <div class="file">%s</div>
  <div class="size">Expected: %d bytes</div>
  <div class="size">Saved: %d bytes</div>
  <a class="btn" href="/">Try Again</a>
</div>
</body>
</html>""" % (fn, expected, saved)).encode("utf-8")


# ---------------------------------------------------------------- HTML page
PAGE = """<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>File Transfer - K.M.S Key Works</title>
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
    font-size: 16px;
    font-weight: bold;
    margin: 0 0 10px 0;
    border-left: 5px solid #f9a825;
    padding-left: 8px;
  }
  .brand-line {
    font-size: 13px;
    line-height: 1.55;
    color: #333;
    margin: 5px 0;
  }
  .brand-line b { color: #0b3d91; }
  .loc a {
    color: #1565c0;
    text-decoration: none;
    word-break: break-all;
    font-size: 13px;
  }
  .upload-title {
    color: #0b3d91;
    font-size: 16px;
    font-weight: bold;
    margin: 0 0 10px 0;
  }
  input[type="file"] {
    width: 100%;
    padding: 8px;
    border: 1px solid #b0bec5;
    border-radius: 6px;
    background: #f9fbfd;
    font-size: 14px;
  }
  input[type="submit"] {
    margin-top: 10px;
    width: 100%;
    padding: 12px;
    font-size: 16px;
    font-weight: bold;
    color: #ffffff;
    background: #2e7d32;
    border: none;
    border-radius: 6px;
    cursor: pointer;
  }
  input[type="submit"]:active { background: #1b5e20; }
  #bar {
    width: 100%;
    height: 22px;
    background: #cfd8dc;
    border-radius: 11px;
    overflow: hidden;
    display: none;
    margin-top: 12px;
  }
  #fill {
    width: 0%;
    height: 100%;
    background: #43a047;
    background: linear-gradient(90deg, #43a047, #66bb6a);
  }
  #status {
    font-family: monospace;
    font-size: 12px;
    margin-top: 8px;
    white-space: pre-wrap;
    background: #f5f7fa;
    border: 1px solid #dde4ec;
    border-radius: 6px;
    padding: 8px;
    color: #333;
    display: none;
  }

  #result { display: none; text-align: center; padding: 10px 0; }
  .ok-box {
    background: #f1f8e9;
    border: 2px solid #2e7d32;
    border-radius: 12px;
    padding: 22px 14px;
  }
  .ok-title {
    color: #2e7d32;
    font-size: 24px;
    font-weight: bold;
    margin-bottom: 16px;
    line-height: 1.3;
  }
  .ok-file {
    color: #0b3d91;
    font-size: 17px;
    font-weight: bold;
    word-break: break-all;
    margin-bottom: 10px;
  }
  .ok-size {
    color: #444;
    font-size: 14px;
    margin-bottom: 6px;
  }
  .ok-btn {
    display: inline-block;
    margin-top: 18px;
    padding: 12px 26px;
    background: #2e7d32;
    color: #ffffff;
    text-decoration: none;
    border-radius: 8px;
    font-weight: bold;
    font-size: 15px;
    cursor: pointer;
  }
  .err-box {
    background: #ffebee;
    border: 2px solid #c62828;
    border-radius: 12px;
    padding: 22px 14px;
  }
  .err-title {
    color: #c62828;
    font-size: 22px;
    font-weight: bold;
    margin-bottom: 14px;
  }

  .footer {
    text-align: center;
    font-size: 11px;
    color: #78909c;
    padding: 10px 8px 20px 8px;
  }
</style>
</head>
<body>

<div class="header">
  <h1>Simple File Transfer Tool<br>for Autel / Xhorse Key Tool &rarr; Laptop</h1>
  <p class="sub">Fast &amp; reliable wireless upload</p>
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

<div class="card">
  <p class="upload-title" id="uploadTitle">Upload File</p>

  <form id="f" method="POST" enctype="multipart/form-data">
    <input type="file" name="file" required>
    <input type="submit" value="Upload">
  </form>

  <div id="bar"><div id="fill"></div></div>
  <div id="status"></div>

  <div id="result"></div>
</div>

<div class="footer">
  &copy; K.M.S Key Works &mdash; Tiruchirappalli
</div>

<script>
(function () {
  var f      = document.getElementById('f');
  var bar    = document.getElementById('bar');
  var fill   = document.getElementById('fill');
  var status = document.getElementById('status');
  var result = document.getElementById('result');
  var title  = document.getElementById('uploadTitle');

  function escapeHtml(s) {
    return String(s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  var supported = false;
  if (window.XMLHttpRequest && window.FormData) {
    try {
      var t = new XMLHttpRequest();
      if ('upload' in t && t.upload) supported = true;
    } catch (e) {}
  }

  if (!supported) {
    f.addEventListener('submit', function () {
      status.style.display = 'block';
      status.textContent = 'Uploading... please wait';
    });
    return;
  }

  f.addEventListener('submit', function (e) {
    e.preventDefault();
    var fd = new FormData(f);
    var xhr = new XMLHttpRequest();
    xhr.open('POST', '/');
    xhr.setRequestHeader('X-Upload-Ajax', '1');

    result.style.display = 'none';
    bar.style.display = 'block';
    fill.style.width = '0%';
    status.style.display = 'block';
    status.textContent = 'Uploading...';

    xhr.upload.onprogress = function (ev) {
      if (ev.lengthComputable) {
        var p = (ev.loaded / ev.total) * 100;
        fill.style.width = p.toFixed(1) + '%';
        status.textContent =
          'Uploading... ' + p.toFixed(1) + '%\n' +
          ev.loaded + ' / ' + ev.total + ' bytes';
      }
    };

    xhr.onload = function () {
      var r;
      try { r = JSON.parse(xhr.responseText); }
      catch (err) { r = null; }

      if (r && r.ok) {
        f.style.display = 'none';
        bar.style.display = 'none';
        status.style.display = 'none';
        title.style.display = 'none';

        var html =
          '<div class="ok-box">' +
            '<div class="ok-title">&#10004; Upload Successful!</div>' +
            '<div class="ok-file">' + escapeHtml(r.filename) + '</div>' +
            '<div class="ok-size">' + escapeHtml(r.size_human) +
              ' &middot; ' + r.size + ' bytes</div>';
        if (r.replaced > 0) {
          html += '<div class="ok-size">Replaced previous: ' +
                  escapeHtml(r.replaced_human) + '</div>';
        }
        html += '<a class="ok-btn" href="/">Upload Another File</a>' +
                '</div>';

        result.innerHTML = html;
        result.style.display = 'block';
      } else {
        bar.style.display = 'none';
        status.style.display = 'none';
        result.innerHTML =
          '<div class="err-box">' +
            '<div class="err-title">&#10008; Upload Failed</div>' +
            '<div class="ok-size">' + escapeHtml((r && r.message) || 'Unknown error') + '</div>' +
            '<a class="ok-btn" href="/">Try Again</a>' +
          '</div>';
        result.style.display = 'block';
      }
    };

    xhr.onerror = function () {
      bar.style.display = 'none';
      status.textContent = 'Upload failed - network error';
    };

    xhr.send(fd);
  });
})();
</script>
</body>
</html>
""".encode("utf-8")


class UploadHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(PAGE)

    def do_POST(self):
        try:
            content_type = self.headers.get("Content-Type", "")
            if "multipart/form-data" not in content_type.lower():
                self.send_error(400, "Invalid Content-Type")
                return

            content_length = int(self.headers.get("Content-Length", 0))
            if content_length <= 0:
                self.send_error(400, "Empty upload")
                return

            print("\nReceiving: %s (%d bytes)"
                  % (human_size(content_length), content_length))

            body = bytearray()
            remaining = content_length
            start_time = time.time()
            draw_progress(0, content_length, start_time)

            while remaining > 0:
                chunk = self.rfile.read(min(CHUNK_SIZE, remaining))
                if not chunk:
                    break
                body.extend(chunk)
                remaining -= len(chunk)
                draw_progress(content_length - remaining,
                              content_length, start_time)

            sys.stdout.write("\n")
            sys.stdout.flush()

            if len(body) != content_length:
                self.send_error(400, "Incomplete upload")
                return

            body = bytes(body)

            message = (
                b"Content-Type: " + content_type.encode("latin-1") +
                b"\r\nMIME-Version: 1.0\r\n\r\n" +
                body
            )
            msg = BytesParser(policy=default).parsebytes(message)

            if not msg.is_multipart():
                self.send_error(400, "Invalid multipart data")
                return

            uploaded = None
            for part in msg.iter_parts():
                if part.get_param("name", header="content-disposition") == "file":
                    filename = part.get_filename()
                    if filename:
                        uploaded = part
                        break

            if uploaded is None:
                self.send_error(400, "No file selected")
                return

            filename = uploaded.get_filename()
            filename = os.path.basename(filename.replace("\\", "/"))
            if not filename:
                self.send_error(400, "Invalid filename")
                return

            file_data = uploaded.get_payload(decode=True)
            if file_data is None:
                self.send_error(400, "Could not read uploaded file")
                return

            filepath = os.path.join(UPLOAD_DIR, filename)

            existing_size = os.path.getsize(filepath) if os.path.exists(filepath) else 0
            expected_size = len(file_data)

            with open(filepath, "wb") as out_file:
                out_file.write(file_data)

            saved_size = os.path.getsize(filepath)

            # ---------- verification (toggle) ----------
            if ENABLE_VERIFY:
                ok = (saved_size == expected_size)
                verify_text = ("OK - size matches" if ok else "MISMATCH!")
            else:
                ok = True
                verify_text = "DISABLED (skipped)"

            print("========== UPLOAD REPORT ==========")
            print("Filename        : %s" % filename)
            print("HTTP received   : %d bytes (%s)"
                  % (content_length, human_size(content_length)))
            print("File part size  : %d bytes (%s)"
                  % (expected_size, human_size(expected_size)))
            print("Existing before : %d bytes (%s)"
                  % (existing_size, human_size(existing_size)))
            print("Saved after     : %d bytes (%s)"
                  % (saved_size, human_size(saved_size)))
            print("Verify          : %s" % verify_text)
            print("Verify enabled  : %s"
                  % ("YES (1)" if ENABLE_VERIFY else "NO (0)"))
            print("Path            : %s" % os.path.abspath(filepath))
            print("===================================\n")

            wants_json = self.headers.get("X-Upload-Ajax", "") == "1"

            if wants_json:
                data = {
                    "ok": ok,
                    "filename": filename,
                    "size": saved_size,
                    "size_human": human_size(saved_size),
                    "replaced": existing_size,
                    "replaced_human": human_size(existing_size),
                    "message": ("File uploaded successfully!"
                                if ok else "SIZE MISMATCH"),
                }
                self.send_response(200)
                self.send_header("Content-Type",
                                 "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps(data).encode("utf-8"))
            else:
                self.send_response(200)
                self.send_header("Content-Type",
                                 "text/html; charset=utf-8")
                self.end_headers()
                if ok:
                    self.wfile.write(success_page(filename,
                                                  saved_size,
                                                  existing_size))
                else:
                    self.wfile.write(error_page(filename,
                                                expected_size,
                                                saved_size))

        except Exception as e:
            print("UPLOAD ERROR:", str(e))
            self.send_error(500, "Upload failed")


if __name__ == "__main__":

    server = HTTPServer(("0.0.0.0", 8000), UploadHandler)

    print("====================================")
    print(" Simple HTTP Upload Server")
    print(" Developed by: K.M.S Key Works")
    print(" Tiruchirappalli, Tamil Nadu")
    print("====================================")
    print("Server running on port 8000")
    print("Upload directory:", os.path.abspath(UPLOAD_DIR))
    print("Verify after upload:", "ENABLED" if ENABLE_VERIFY else "DISABLED")
    print("====================================")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped")
    finally:
        server.server_close()