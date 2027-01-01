"""A local stand-in for a YouTube watch page, so the tests don't have to visit YouTube every time.

It copies what the real page was seen to do (Firefox 162, 2027-01-01): one <video> reused for every
video, the speed back at 1 when a new one loads, and the wide-mode button deaf while the page starts.
"""
import io
import threading
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PAGE = """<!DOCTYPE html><title>Fake YouTube</title>
<style>
body{margin:0} #masthead-container{position:fixed;top:0;left:0;right:0;height:56px;background:#ddd;z-index:2020}
#page-manager{margin-top:56px} #full-bleed-container{height:400px;background:#000} #movie_player{height:100%;position:relative}
video{width:100%;height:100%} ytd-watch-flexy,ytd-watch-next-secondary-results-renderer{display:block}
</style>
<div id="masthead-container" class="ytd-app"><div id="masthead"><input name="search_query"></div></div>
<div id="page-manager" class="ytd-app"><ytd-watch-flexy><div id="full-bleed-container">
<div id="movie_player" class="html5-video-player"><video autoplay></video><button class="ytp-size-button">wide</button></div>
</div></ytd-watch-flexy>
<ytd-watch-next-secondary-results-renderer><a href="/watch?v=next">next</a></ytd-watch-next-secondary-results-renderer></div>
<script>
const v = document.querySelector('video'), flexy = document.querySelector('ytd-watch-flexy'), born = performance.now();
const load = () => { v.src = '/' + new URLSearchParams(location.search).get('v') + '.wav'; v.play(); };
const go = (url) => { history.pushState({}, '', url); load(); window.dispatchEvent(new CustomEvent('yt-navigate-finish')); };
const wide = () => { if (performance.now() - born > 1500) flexy.toggleAttribute('theater'); };
document.querySelector('.ytp-size-button').onclick = wide;
document.addEventListener('keydown', (e) => { if (e.key === 't' && e.target.tagName !== 'INPUT') wide(); });
document.querySelector('a').onclick = (e) => { e.preventDefault(); go(e.target.href); };
document.querySelector('#movie_player').setPlaybackRate = (r) => { v.playbackRate = r; };
v.onended = () => go('/watch?v=next');
window.go = go;
load();
</script>"""


def silence(seconds):
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(1)
        w.setframerate(8000)
        w.writeframes(b"\x80" * 8000 * seconds)
    return out.getvalue()


SOUNDS = {"/short.wav": silence(19), "/long.wav": silence(300), "/next.wav": silence(300)}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0]
        body = SOUNDS.get(path) or PAGE.encode()
        first, last = 0, len(body) - 1
        asked = self.headers.get("Range")
        if asked:  # the browser needs this to jump around in a file
            a, b = asked.removeprefix("bytes=").split("-")
            first, last = int(a), int(b) if b else last
        self.send_response(206 if asked else 200)
        self.send_header("Content-Type", "audio/wav" if path in SOUNDS else "text/html; charset=utf-8")
        self.send_header("Accept-Ranges", "bytes")
        if asked:
            self.send_header("Content-Range", f"bytes {first}-{last}/{len(body)}")
        self.send_header("Content-Length", str(last - first + 1))
        self.end_headers()
        try:
            self.wfile.write(body[first:last + 1])
        except ConnectionError:
            pass

    def log_message(self, *args):
        pass


def serve():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}"
