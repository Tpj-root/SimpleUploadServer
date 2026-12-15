# Fixed Simple HTTP Upload Server (Upgraded)
# Compatible with older Android browsers and Python 3.13+

import os
import sys
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from email.parser import BytesParser
from email.policy import default

UPLOAD_DIR = "uploads"
CHUNK_SIZE = 65536          # 64 KB per read for progress updates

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
        return                              # piped output: only show final 100%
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


# ---------------------------------------------------------------- HTML page
PAGE = b"""<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>File Upload Server</title>
<style>
  body { font-family: sans-serif; padding: 12px; }
  #bar  { width: 100%; height: 20px; background: #ddd; display: none; margin-top: 10px; }
  #fill { width: 0%; height: 100%; background: #4caf50; }
  #status { font-family: monospace; margin-top: 8px; white-space: pre-wrap; }
</style>
</head>
<body>
<h2>Upload File</h2>

<form id="f" method="POST" enctype="multipart/form-data">
  <input type="file" name="file" required>
  <br><br>
  <input type="submit" value="Upload">
</form>

<div id="bar"><div id="fill"></div></div>
<div id="status"></div>

<script>
(function () {
  var f      = document.getElementById('f');
  var bar    = document.getElementById('bar');
  var fill   = document.getElementById('fill');
  var status = document.getElementById('status');

  /* Feature-detect XHR upload progress.
     Old Android / old browsers fail this test and just use the plain form. */
  var supported = false;
  if (window.XMLHttpRequest && window.FormData) {
    try {
      var t = new XMLHttpRequest();
      if ('upload' in t && t.upload) supported = true;
    } catch (e) {}
  }

  if (!supported) {
    /* Fallback path: plain form submit still works. Just show text. */
    f.addEventListener('submit', function () {
      status.textContent = 'Uploading... please wait';
    });
    return;
  }

  f.addEventListener('submit', function (e) {
    e.preventDefault();
    var fd = new FormData(f);
    var xhr = new XMLHttpRequest();
    xhr.open('POST', '/');

    bar.style.display = 'block';
    fill.style.width = '0%';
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
      fill.style.width = '100%';
      status.textContent = 'Done:\n' + xhr.responseText;
    };
    xhr.onerror = function () {
      status.textContent = 'Upload failed';
    };
    xhr.send(fd);
  });
})();
</script>
</body>
</html>
"""


class UploadHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(PAGE)

    def do_POST(self):
        try:
            # ---------- unchanged header checks ----------
            content_type = self.headers.get("Content-Type", "")
            if "multipart/form-data" not in content_type.lower():
                self.send_error(400, "Invalid Content-Type")
                return

            content_length = int(self.headers.get("Content-Length", 0))
            if content_length <= 0:
                self.send_error(400, "Empty upload")
                return

            # ---------- NEW: chunked read + progress bar ----------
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

            # ---------- unchanged multipart parsing ----------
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

            # ---------- NEW: before / after size verification ----------
            existing_size = os.path.getsize(filepath) if os.path.exists(filepath) else 0
            expected_size = len(file_data)

            with open(filepath, "wb") as out_file:
                out_file.write(file_data)

            saved_size = os.path.getsize(filepath)
            ok = (saved_size == expected_size)

            # ---------- NEW: report ----------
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
            print("Verify          : %s"
                  % ("OK - size matches" if ok else "MISMATCH!"))
            print("Path            : %s" % os.path.abspath(filepath))
            print("===================================\n")

            # ---------- response ----------
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()

            if ok:
                response = (
                    "File uploaded successfully!\n"
                    "Filename : %s\n"
                    "Received : %d bytes\n"
                    "Saved    : %d bytes\n"
                    "Verify   : OK\n"
                    "Replaced : %d bytes (previous file)"
                ) % (filename, expected_size, saved_size, existing_size)
            else:
                response = (
                    "File uploaded but SIZE MISMATCH!\n"
                    "Filename : %s\n"
                    "Expected : %d bytes\n"
                    "Saved    : %d bytes"
                ) % (filename, expected_size, saved_size)

            self.wfile.write(response.encode("utf-8"))

        except Exception as e:
            print("UPLOAD ERROR:", str(e))
            self.send_error(500, "Upload failed")


if __name__ == "__main__":

    server = HTTPServer(("0.0.0.0", 8000), UploadHandler)

    print("====================================")
    print(" Simple HTTP Upload Server")
    print("====================================")
    print("Server running on port 8000")
    print("Upload directory:", os.path.abspath(UPLOAD_DIR))
    print("====================================")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped")
    finally:
        server.server_close()