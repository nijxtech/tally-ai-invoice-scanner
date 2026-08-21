from http.server import HTTPServer, BaseHTTPRequestHandler

class MockTallyHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        print("\n📥 XML Received from app.py!")
        
        # Fake Tally Success Response
        self.send_response(200)
        self.send_header('Content-Type', 'text/xml')
        self.end_headers()
        self.wfile.write(b"<ENVELOPE><BODY><DATA><CREATED>1</CREATED></DATA></BODY></ENVELOPE>")

print("🚀 Mock Tally Server running on http://localhost:9000")
server = HTTPServer(('localhost', 9000), MockTallyHandler)
server.serve_forever()