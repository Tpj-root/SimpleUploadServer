# Fixed Simple HTTP Upload Server (Folder & Multiple File Support)
# Compatible with older Android browsers and Python 3.13+

import os
from http.server import HTTPServer, BaseHTTPRequestHandler
from email.parser import BytesParser
from email.policy import default

UPLOAD_DIR = "uploads"

os.makedirs(UPLOAD_DIR, exist_ok=True)


def safe_relative_path(filename):
    """
    Convert a browser-supplied filename (which may contain a relative path
    like 'myfolder/sub/file.txt') into a safe relative path.
    Returns None if the path is invalid or attempts directory traversal.
    """
    filename = filename.replace("\\", "/")

    parts = []
    for part in filename.split("/"):
        if part in ("", ".", ".."):
            continue
        part = part.replace("\x00", "")
        if part:
            parts.append(part)

    if not parts:
        return None

    return os.path.join(*parts)


class UploadHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()

        # NOTE: use a normal str + encode("utf-8") so non-ASCII
        # characters (like – or emoji) are allowed in the HTML.
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>File Upload Server</title>
        </head>
        <body>
            <h2>Upload Single File</h2>
            <p>(Works on all browsers, including old Android)</p>
            <form method="POST" enctype="multipart/form-data">
                <input type="file" name="file" required>
                <br><br>
                <input type="submit" value="Upload File">
            </form>

            <hr>

            <h2>Upload Multiple Files / Folder</h2>
            <p>(Folder selection works on modern browsers. Old Android browsers
               may only allow multiple files or single files – the form below
               will still work, but folder structure may not be preserved.)</p>
            <form method="POST" enctype="multipart/form-data">
                <input type="file" name="files" multiple webkitdirectory>
                <br><br>
                <input type="submit" value="Upload Files / Folder">
            </form>
        </body>
        </html>
        """
        self.wfile.write(html.encode("utf-8"))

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

            body = self.rfile.read(content_length)

            if len(body) != content_length:
                self.send_error(400, "Incomplete upload")
                return

            message = (
                b"Content-Type: " + content_type.encode("latin-1") +
                b"\r\nMIME-Version: 1.0\r\n\r\n" +
                body
            )

            msg = BytesParser(policy=default).parsebytes(message)

            if not msg.is_multipart():
                self.send_error(400, "Invalid multipart data")
                return

            uploaded_files = []
            errors = []

            for part in msg.iter_parts():

                field_name = part.get_param("name", header="content-disposition")

                if field_name not in ("file", "files"):
                    continue

                filename = part.get_filename()
                if not filename:
                    continue

                rel_path = safe_relative_path(filename)
                if rel_path is None:
                    errors.append(f"Skipped invalid filename: {filename}")
                    continue

                file_data = part.get_payload(decode=True)
                if file_data is None:
                    file_data = b""

                filepath = os.path.join(UPLOAD_DIR, rel_path)

                abs_upload = os.path.abspath(UPLOAD_DIR)
                abs_filepath = os.path.abspath(filepath)
                if not (abs_filepath == abs_upload or
                        abs_filepath.startswith(abs_upload + os.sep)):
                    errors.append(f"Skipped path traversal attempt: {filename}")
                    continue

                parent_dir = os.path.dirname(filepath)
                if parent_dir:
                    os.makedirs(parent_dir, exist_ok=True)

                with open(filepath, "wb") as out_file:
                    out_file.write(file_data)

                saved_size = os.path.getsize(filepath)
                display_name = rel_path.replace(os.sep, "/")
                uploaded_files.append((display_name, saved_size, filepath))

                print("\n========== UPLOAD SUCCESS ==========")
                print("Filename :", display_name)
                print("Size     :", saved_size, "bytes")
                print("Path     :", os.path.abspath(filepath))
                print("====================================\n")

            if not uploaded_files:
                error_msg = "No valid files were uploaded."
                if errors:
                    error_msg += " " + "; ".join(errors)
                self.send_error(400, error_msg)
                return

            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()

            response_lines = ["Upload complete!", ""]
            response_lines.append(f"Total files saved: {len(uploaded_files)}")
            response_lines.append("")
            for name, size, path in uploaded_files:
                response_lines.append(
                    f"- {name}  ({size} bytes)  ->  {os.path.abspath(path)}"
                )
            if errors:
                response_lines.append("")
                response_lines.append("Warnings:")
                for err in errors:
                    response_lines.append(f"  ! {err}")

            self.wfile.write("\n".join(response_lines).encode("utf-8"))

        except Exception as e:
            print("UPLOAD ERROR:", str(e))
            self.send_error(500, "Upload failed")


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 8000), UploadHandler)

    print("====================================")
    print(" Simple HTTP Upload Server")
    print(" (Single + Multiple + Folder)")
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