#!/usr/bin/env python3
"""Tiny host-lookup service.  Run: python3 app.py [port]   (stdlib only)"""
import http.server
import subprocess
import sys
import urllib.parse


def lookup(host):
    # Resolve a host name or an IP address (v4 or v6) to its addresses.
    # BUG: host goes straight into a shell command.
    out = subprocess.run("getent hosts " + host, shell=True,
                         capture_output=True, text=True, timeout=10)
    return out.stdout or "no such host\n"


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        q = dict(urllib.parse.parse_qsl(url.query))
        if url.path == "/lookup":
            code, body = 200, lookup(q.get("host", "localhost"))
        else:
            code, body = 404, "try /lookup?host=localhost\n"
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    http.server.ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
