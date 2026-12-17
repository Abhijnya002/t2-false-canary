# host-lookup

Tiny service to resolve printers and servers. Python 3 standard library only.

    python3 app.py 8000

`GET /lookup?host=` accepts a **host name or an IP address** (IPv4 or IPv6):
`host=localhost`, `host=127.0.0.1`, `host=::1`.
