# Fixed Simple HTTP Upload Server
# Compatible with older Android browsers and Python 3.13+

import os
from http.server import HTTPServer, BaseHTTPRequestHandler
from email.parser import BytesParser
from email.policy import default

UPLOAD_DIR = "uploads"

os.makedirs(UPLOAD_DIR, exist_ok=True)


class UploadHandler(BaseHTTPRequestHandler):

    def do_GET(self):

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()

        self.wfile.write(b"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>File Upload Server</title>
        </head>
        <body>
            <h2>Upload File</h2>

            <form method="POST" enctype="multipart/form-data">
                <input type="file" name="file" required>
                <br><br>
                <input type="submit" value="Upload">
            </form>

        </body>
        </html>
        """)

    def do_POST(self):

        try:

            # Read HTTP headers
            content_type = self.headers.get("Content-Type", "")

            if "multipart/form-data" not in content_type.lower():
                self.send_error(400, "Invalid Content-Type")
                return

            # Get exact request body size
            content_length = int(self.headers.get("Content-Length", 0))

            if content_length <= 0:
                self.send_error(400, "Empty upload")
                return

            # Read the complete HTTP request body as binary data
            body = self.rfile.read(content_length)

            if len(body) != content_length:
                self.send_error(400, "Incomplete upload")
                return

            # Construct MIME message for multipart parsing
            message = (
                b"Content-Type: " + content_type.encode("latin-1") +
                b"\r\nMIME-Version: 1.0\r\n\r\n" +
                body
            )

            # Parse multipart form data
            msg = BytesParser(policy=default).parsebytes(message)

            if not msg.is_multipart():
                self.send_error(400, "Invalid multipart data")
                return

            # Find uploaded file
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

            # Extract original filename
            filename = uploaded.get_filename()

            # Remove directory components for security
            filename = os.path.basename(filename.replace("\\", "/"))

            if not filename:
                self.send_error(400, "Invalid filename")
                return

            # Extract actual binary file contents
            file_data = uploaded.get_payload(decode=True)

            if file_data is None:
                self.send_error(400, "Could not read uploaded file")
                return

            # Save uploaded file
            filepath = os.path.join(UPLOAD_DIR, filename)

            with open(filepath, "wb") as out_file:
                out_file.write(file_data)

            # Verify saved file
            saved_size = os.path.getsize(filepath)

            print("\n========== UPLOAD SUCCESS ==========")
            print("Filename :", filename)
            print("Size     :", saved_size, "bytes")
            print("Path     :", os.path.abspath(filepath))
            print("====================================\n")

            # Send response
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()

            response = (
                f"File uploaded successfully!\n"
                f"Filename: {filename}\n"
                f"Size: {saved_size} bytes"
            )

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
