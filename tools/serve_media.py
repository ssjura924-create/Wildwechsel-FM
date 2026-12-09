#!/usr/bin/env python3
"""Small range-capable media server for iPhone previews.

Run: python3 tools/serve_media.py --port 12000
"""
import argparse
import html
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "output"
FILES = {
    "/test-5s.mp4": ("wildwechsel-ralle-koerperkontakt-test-5s.mp4", "video/mp4"),
    "/film-22s.mp4": ("wildwechsel-ralle-koerperkontakt-22s-delivery.mp4", "video/mp4"),
    "/film-22s-softsub.mp4": ("wildwechsel-ralle-koerperkontakt-22s-softsub.mp4", "video/mp4"),
    "/film-22s.srt": ("wildwechsel-ralle-koerperkontakt-22s.srt", "text/plain; charset=utf-8"),
    "/contact.jpg": ("wildwechsel-ralle-koerperkontakt-contact.jpg", "image/jpeg"),
    "/hf-wan-startle.mp4": ("wildwechsel-hf-wan-startle-preview.mp4", "video/mp4"),
    "/hf-wan-startle-contact.jpg": ("wildwechsel-hf-wan-startle-contact.jpg", "image/jpeg"),
}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _route(self):
        path = self.path.split("?", 1)[0]
        if path in FILES:
            name, ctype = FILES[path]
            return ROOT / name, ctype
        return None, None

    def _send_headers(self, code, length, ctype, start=0, end=None, total=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "public, max-age=3600")
        if code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{total}")
        self.end_headers()

    def do_HEAD(self):
        path, ctype = self._route()
        if path is None:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            return
        size = path.stat().st_size
        rng = self.headers.get("Range")
        if rng:
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", rng.strip())
            if m:
                a, b = m.groups()
                start = int(a) if a else max(0, size - int(b))
                end = min(int(b) if b else size - 1, size - 1)
                if start >= size or end < start:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
                self._send_headers(206, end - start + 1, ctype, start, end, size)
                return
        self._send_headers(200, size, ctype)

    def do_GET(self):
        path, ctype = self._route()
        if path is None:
            body = (
                "<!doctype html><meta name=viewport content='width=device-width'>"
                "<h1>Wildwechsel FM</h1>"
                "<p><a href='/test-5s.mp4'>Körperkontakt 5-s-Test</a></p>"
                "<p><a href='/film-22s.mp4'>Körperkontakt 22-s-Film</a></p>"
                "<p><a href='/hf-wan-startle.mp4'>HF Wan2.2 Roh-Test (nicht abgenommen)</a></p>"
                "<p><a href='/hf-wan-startle-contact.jpg'>HF Wan2.2 Kontaktbogen</a></p>"
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        size = path.stat().st_size
        start, end = 0, size - 1
        code = 200
        rng = self.headers.get("Range")
        if rng:
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", rng.strip())
            if not m:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            a, b = m.groups()
            start = int(a) if a else max(0, size - int(b))
            end = min(int(b) if b else size - 1, size - 1)
            if start >= size or end < start:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            code = 206
        self._send_headers(code, end - start + 1, ctype, start, end, size)
        with path.open("rb") as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = f.read(min(1024 * 1024, left))
                if not chunk:
                    break
                self.wfile.write(chunk)
                left -= len(chunk)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=12000)
    args = parser.parse_args()
    ThreadingHTTPServer(("0.0.0.0", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
