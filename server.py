import http.server
import socketserver
import json
import os
import urllib.parse
import shutil
from datetime import datetime

PORT = 8000
PRODUCTS_FILE = 'products.json'
UPLOAD_DIR = 'uploads'

if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

def load_products():
    if os.path.exists(PRODUCTS_FILE):
        try:
            with open(PRODUCTS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading products: {e}")
    return []

def save_products(products):
    try:
        with open(PRODUCTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(products, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error saving products: {e}")
        return False

class GamingHubHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Enable CORS and caching headers
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path

        if path == '/api/products':
            products = load_products()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(json.dumps(products, ensure_ascii=False).encode('utf-8'))
            return

        # Default fallback to index.html if root
        if path == '/' or path == '':
            self.path = '/index.html'

        return super().do_GET()

    def do_POST(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path

        content_length = int(self.headers.get('Content-Length', 0))

        if path == '/api/login':
            body = self.rfile.read(content_length).decode('utf-8')
            data = json.loads(body) if body else {}
            email = data.get('email', '').strip().lower()
            password = data.get('password', '')

            # Admin check for gaming.hub.ma@gmail.com
            if email == 'gaming.hub.ma@gmail.com':
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                response = {
                    'success': True,
                    'user': {
                        'email': 'gaming.hub.ma@gmail.com',
                        'role': 'admin',
                        'name': 'Gaming Hub Admin'
                    },
                    'token': 'admin-session-token-ghma'
                }
                self.wfile.write(json.dumps(response).encode('utf-8'))
            else:
                self.send_response(401)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                response = {'success': False, 'message': 'Invalid admin email address.'}
                self.wfile.write(json.dumps(response).encode('utf-8'))
            return

        if path == '/api/products':
            body = self.rfile.read(content_length).decode('utf-8')
            new_product = json.loads(body) if body else {}
            
            products = load_products()
            existing_idx = next((i for i, p in enumerate(products) if p['id'] == new_product.get('id')), None)
            
            if existing_idx is not None:
                # Update existing product
                products[existing_idx] = new_product
            else:
                # Add new product
                if not new_product.get('id'):
                    new_product['id'] = f"prod-{int(datetime.now().timestamp() * 1000)}"
                new_product['dateAdded'] = datetime.now().isoformat() + 'Z'
                products.insert(0, new_product)

            save_products(products)
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(json.dumps({'success': True, 'product': new_product}, ensure_ascii=False).encode('utf-8'))
            return

        if path == '/api/products/delete':
            body = self.rfile.read(content_length).decode('utf-8')
            data = json.loads(body) if body else {}
            product_id = data.get('id')

            products = load_products()
            products = [p for p in products if p['id'] != product_id]
            save_products(products)

            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'success': True, 'id': product_id}).encode('utf-8'))
            return

        if path == '/api/upload':
            # Binary or base64 file upload handler
            body = self.rfile.read(content_length).decode('utf-8')
            data = json.loads(body) if body else {}
            filename = data.get('filename', f"upload_{int(datetime.now().timestamp())}.png")
            filedata_b64 = data.get('data', '')

            import base64
            if ',' in filedata_b64:
                filedata_b64 = filedata_b64.split(',')[1]

            filepath = os.path.join(UPLOAD_DIR, filename)
            with open(filepath, 'wb') as f:
                f.write(base64.b64decode(filedata_b64))

            url = f"/uploads/{filename}"
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'success': True, 'url': url}).encode('utf-8'))
            return

        self.send_response(404)
        self.end_headers()

class ThreadedHTTPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True

if __name__ == '__main__':
    print(f"Starting Gaming Hub MA Server on http://localhost:{PORT}...")
    with ThreadedHTTPServer(("", PORT), GamingHubHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped gracefully.")
