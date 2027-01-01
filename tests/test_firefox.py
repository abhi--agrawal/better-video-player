"""Tries the built add-on in real Firefox, on the stand-in page or (SITE=youtube) on YouTube itself.

Usage: test_firefox.py <group>; see run.sh.
"""
import json
import os
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import fake_youtube
from selenium import webdriver
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service

ROOT = Path(__file__).parent.parent
ENV = Path.home() / ".cache/fd-e2e"
SHOTS = Path(os.environ["SHOTS"]) if "SHOTS" in os.environ else None
ADDON = sorted((ROOT / "dist").glob("better-video-player-*.zip"))[-1]
REAL = os.environ.get("SITE") == "youtube"
SITE = "https://www.youtube.com" if REAL else fake_youtube.serve()
ZOO = SITE + "/watch?v=" + ("jNQXAC9IVRw" if REAL else "short")  # 19 seconds
LONG = SITE + "/watch?v=" + ("dQw4w9WgXcQ" if REAL else "long")
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   got: {detail}"), flush=True)


def wait(fn, secs=15):
    end = time.time() + secs
    while True:
        try:
            got = fn()
        except Exception as e:  # page still changing under us
            got = None if time.time() < end else e
        if (got and not isinstance(got, Exception)) or time.time() > end:
            return got
        time.sleep(0.2)


def start(width=1400):
    o = Options()
    o.binary_location = str(ENV / "firefox/firefox")
    for a in ("-headless", f"--width={width}", "--height=850"):
        o.add_argument(a)
    o.set_preference("media.autoplay.default", 0)
    o.set_preference("media.volume_scale", "0.0")
    o.set_preference("extensions.webextensions.uuids", '{"%s":"11111111-2222-4333-8444-555555555555"}' % addon_id())
    d = webdriver.Firefox(options=o, service=Service(str(ENV / "geckodriver"), log_output=os.devnull,
                                                     service_args=["--allow-system-access"]))
    with tempfile.TemporaryDirectory() as tmp:
        d.install_addon(str(ADDON if REAL else for_stand_in(Path(tmp))), temporary=True)
    return d


def for_stand_in(folder):
    """The built add-on, the same except that it runs on the stand-in page."""
    out = folder / "addon.zip"
    with zipfile.ZipFile(ADDON) as a, zipfile.ZipFile(out, "w") as b:
        for name in a.namelist():
            data = a.read(name)
            if name == "patterns.js":  # the stand-in plays the part of youtube.com
                real = rb"(^|\.)youtube\.com$"
                assert data.count(real) == 1
                data = data.replace(real, rb"^127\.0\.0\.1$")
            if name == "manifest.json":
                manifest = json.loads(data)
                for script in manifest["content_scripts"]:
                    script["matches"] = ["http://127.0.0.1/*"]
                data = json.dumps(manifest).encode()
            b.writestr(name, data)
    return out


def addon_id():
    return json.loads((ROOT / "extension/manifest.json").read_text())["browser_specific_settings"]["gecko"]["id"]


EXT = "moz-extension://11111111-2222-4333-8444-555555555555/"
RATE = "const v=document.querySelector('#movie_player video');return v&&v.readyState>=3&&!v.paused?v.playbackRate:null"
BOX = "const c=document.querySelector('#movie_player .vsc-controller');return c&&c.shadowRoot.querySelector('.draggable').textContent"


def js(d, s, *a):
    return d.execute_script(s, *a)


def open_video(d, url=LONG):
    d.get(url)
    if "/sorry/" in d.current_url:
        raise SystemExit("Google asks for a robot check: stop, and try the YouTube run again much later")
    wait(lambda: js(d, RATE) and js(d, BOX))


def open_page(d, page):
    """Opens one of the add-on's own pages; WebDriver refuses to go there itself."""
    with d.context(d.CONTEXT_CHROME):
        js(d, "gBrowser.selectedBrowser.loadURI(Services.io.newURI(arguments[0]),"
              "{triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()})", EXT + page)
    wait(lambda: d.current_url == EXT + page and js(d, "return document.readyState") == "complete")
    time.sleep(0.5)  # the page fills itself from storage


def press(d, keys, times=1):
    for _ in range(times):
        ActionChains(d).send_keys(keys).perform()
        time.sleep(0.15)


def near(a, b):
    return isinstance(a, (int, float)) and abs(a - b) < 0.011


def rate_is(d, want, secs=12):
    wait(lambda: near(js(d, RATE), want), secs)
    time.sleep(1.5)  # a late reset by YouTube must show up too
    return near(js(d, RATE), want), js(d, RATE)


def keys(d):
    open_video(d)
    check("speed box shows 1.00 at first", js(d, BOX) == "1.00", js(d, BOX))
    press(d, "d", 3)
    check("D speeds up, box follows", near(js(d, RATE), 1.3) and js(d, BOX) == "1.30", (js(d, RATE), js(d, BOX)))
    press(d, "s")
    check("S slows down", near(js(d, RATE), 1.2), js(d, RATE))
    press(d, "r")
    check("R resets to 1", near(js(d, RATE), 1.0), js(d, RATE))
    press(d, "g")
    check("G goes to 1.8", near(js(d, RATE), 1.8), js(d, RATE))
    t = js(d, "const v=document.querySelector('#movie_player video');v.currentTime=60;return 60")
    time.sleep(1)
    press(d, "x")
    time.sleep(0.5)
    t2 = js(d, "return document.querySelector('#movie_player video').currentTime")
    check("X jumps ahead 10 s", 69.5 < t2 < 76, t2)
    press(d, "z")
    time.sleep(0.5)
    t3 = js(d, "return document.querySelector('#movie_player video').currentTime")
    check("Z goes back 10 s", t2 - 10.5 < t3 < t2 - 5, (t2, t3))
    hidden = "return document.querySelector('#movie_player .vsc-controller').classList.contains('vsc-hidden')"
    press(d, "v")
    a = js(d, hidden)
    press(d, "v")
    check("V hides and shows the box", a and not js(d, hidden), a)
    js(d, "document.querySelector('#movie_player .vsc-controller').shadowRoot.querySelector('[data-action=faster]').click()")
    check("the box's + button works", near(js(d, RATE), 1.9), js(d, RATE))
    ActionChains(d).move_by_offset(700, 2).perform()
    time.sleep(0.6)
    box = d.find_element("css selector", "#masthead input[name=search_query]")
    box.click()
    press(d, "d")
    check("typing in search does not change the speed", near(js(d, RATE), 1.9), js(d, RATE))


def carry(d):
    open_video(d, ZOO)
    press(d, "d", 5)
    first = d.current_url
    js(d, "[...document.querySelectorAll('ytd-watch-next-secondary-results-renderer a[href^=\"/watch\"]')]"
          ".find(a=>a.offsetParent&&!a.href.includes('list=')).click()")
    wait(lambda: d.current_url != first)
    time.sleep(2)
    check("speed carries to a clicked video", *rate_is(d, 1.5))
    open_video(d)
    check("speed carries to a fresh page", *rate_is(d, 1.5))
    wait(lambda: not js(d, "return !!document.querySelector('.ad-showing')"), 40)  # ads have their own speed
    js(d, "document.querySelector('#movie_player').setPlaybackRate(1.25)")
    time.sleep(1)
    check("YouTube's own speed menu still works", *rate_is(d, 1.25))
    open_video(d)
    check("a speed set in YouTube's menu carries too", *rate_is(d, 1.25))
    d.switch_to.new_window("tab")
    open_video(d)
    check("speed carries to a new tab", *rate_is(d, 1.25))


def carry_browse(d):
    open_video(d, ZOO)
    press(d, "d", 5)
    d.get("https://www.youtube.com/results?search_query=blender+open+movie")
    thumb = wait(lambda: [e for e in d.find_elements("css selector", "ytd-video-renderer ytd-thumbnail") if e.is_displayed()][0])
    ActionChains(d).move_to_element(thumb).perform()
    time.sleep(4)  # the preview starts playing
    ActionChains(d).click().perform()
    wait(lambda: "/watch" in d.current_url)
    check("speed survives a hover preview and opening from search", *rate_is(d, 1.5))
    d.get("https://www.youtube.com/shorts")
    time.sleep(6)
    open_video(d)
    check("speed survives a visit to Shorts", *rate_is(d, 1.5))


def autoplay(d):
    open_video(d, ZOO)
    press(d, "d", 5)
    first = d.current_url
    time.sleep(1)
    js(d, "const b=document.querySelector('.ytp-autonav-toggle-button');if(b&&b.getAttribute('aria-checked')!='true')b.click();"
          "document.querySelector('#movie_player video').currentTime=17")
    wait(lambda: d.current_url != first, 25)
    check("the next video starts by itself", d.current_url != first, d.current_url)
    check("speed carries to the autoplayed video", *rate_is(d, 1.5))


PLAYER_H = "return Math.round(document.querySelector('#movie_player').getBoundingClientRect().height)"
BAR_BOTTOM = "return Math.round(document.querySelector('#masthead-container').getBoundingClientRect().bottom)"


def player(d):
    open_video(d, ZOO)
    full = js(d, "return innerHeight")
    wait(lambda: js(d, PLAYER_H) == full)
    time.sleep(1.5)
    check("player fills the window on a first visit", js(d, PLAYER_H) == full, (js(d, PLAYER_H), full))
    check("top bar is hidden", js(d, BAR_BOTTOM) <= 0, js(d, BAR_BOTTOM))
    if SHOTS:
        d.save_screenshot(str(SHOTS / "player.png"))
    ActionChains(d).move_by_offset(700, 2).perform()
    time.sleep(0.6)
    check("top bar comes back at the top edge", js(d, BAR_BOTTOM) > 40, js(d, BAR_BOTTOM))
    ActionChains(d).move_by_offset(0, 400).perform()
    time.sleep(1)
    check("top bar hides again", js(d, BAR_BOTTOM) <= 0, js(d, BAR_BOTTOM))
    ActionChains(d).key_down(Keys.ALT).send_keys("b").key_up(Keys.ALT).perform()
    time.sleep(1)
    check("Alt+B turns it off", js(d, PLAYER_H) < full and js(d, BAR_BOTTOM) > 40, (js(d, PLAYER_H), js(d, BAR_BOTTOM)))
    ActionChains(d).key_down(Keys.ALT).send_keys("b").key_up(Keys.ALT).perform()
    time.sleep(1)
    check("Alt+B turns it on again", js(d, PLAYER_H) == full, js(d, PLAYER_H))
    press(d, "t")
    time.sleep(1)
    left = js(d, "return !document.querySelector('ytd-watch-flexy').hasAttribute('theater')")
    time.sleep(2)
    check("leaving wide mode with T sticks", left and js(d, "return !document.querySelector('ytd-watch-flexy').hasAttribute('theater')"))


def narrow(d):
    open_video(d, ZOO)
    time.sleep(3)
    seen = set()
    for _ in range(30):
        seen.add(js(d, "return document.querySelector('ytd-watch-flexy').hasAttribute('theater')"))
        time.sleep(0.1)
    check("wide mode does not flicker in a narrow window", len(seen) == 1, seen)


def settings(d):
    open_page(d, "options.html")
    remember = "return document.getElementById('rememberSpeed').checked"
    check("settings: remember speed is on from the start", js(d, remember), js(d, remember))
    shown = js(d, "return ['display','slower','faster','rewind','advance','reset','fast'].map(i=>document.querySelector('#'+i+' .customKey').value).join('')")
    check("settings: all seven shortcuts are listed", shown == "VSDZXRG", shown)
    if SHOTS:
        d.save_screenshot(str(SHOTS / "settings.png"))
    d.find_element("id", "add").click()
    row = d.find_elements("css selector", ".customs")[-1]
    row.find_element("css selector", ".customDo").send_keys("Preferred")
    row.find_element("css selector", ".customKey").send_keys("h")
    row.find_element("css selector", ".customValue").send_keys("2.5")
    js(d, "const v=document.querySelector('#faster .customValue');v.value='0.25'")
    d.find_element("id", "save").click()
    time.sleep(1)
    open_video(d)
    press(d, "d")
    check("a changed step is used", near(js(d, RATE), 1.25), js(d, RATE))
    press(d, "h")
    check("an added shortcut works", near(js(d, RATE), 2.5), js(d, RATE))
    open_page(d, "options.html")
    js(d, "document.getElementById('rememberSpeed').click()")
    d.find_element("id", "save").click()
    time.sleep(1)
    open_video(d)
    check("with remember speed off, a video starts at 1", *rate_is(d, 1.0))
    open_page(d, "options.html")
    d.find_element("id", "restore").click()
    time.sleep(1)
    check("restore defaults turns remember speed back on", js(d, remember), js(d, remember))


def pages(d):
    def save(speed, player):
        open_page(d, "options.html")
        js(d, "document.getElementById('speedPages').value=arguments[0];document.getElementById('playerPages').value=arguments[1]", speed, player)
        d.find_element("id", "save").click()
        time.sleep(0.5)
        return d.find_element("id", "status").text

    def state():
        """(speed box shown, D changes the speed, player fills the window)"""
        time.sleep(2.5)  # wide mode needs a moment
        before = js(d, RATE)
        press(d, "d")
        box = js(d, "return getComputedStyle(document.querySelector('#movie_player .vsc-controller')).display!='none'")
        return box, js(d, RATE) != before, js(d, PLAYER_H) == js(d, "return innerHeight")

    got = save("/v=(next/i", "x")
    check("a broken regex is refused and named", "speed control" in got and "/v=(next/i" in got, got)
    got = save("x", "/[/")
    check("a broken player regex is refused too", "bigger player" in got, got)
    save("/V=LONG$/gi", "/v=ne+xt/")
    open_page(d, "options.html")
    got = js(d, "return [document.getElementById('speedPages').value,document.getElementById('playerPages').value]")
    check("both lists are kept", got == ["/V=LONG$/gi", "/v=ne+xt/"], got)
    open_video(d)
    got = state()
    check("only the speed control is listed here: no bigger player", got == (True, True, False), got)
    press(d, "d", 4)
    js(d, "window.go('/watch?v=next')")
    got = state()
    check("only the bigger player is listed here: no speed control after clicking there", got == (False, False, True), got)
    check("speed is normal there", near(js(d, RATE), 1.0), js(d, RATE))
    js(d, "window.go('/watch?v=long')")
    check("back again: the chosen speed returns", *rate_is(d, 1.5))
    got = state()
    check("back again: each part follows its own list", got == (True, True, False), got)
    d.get(SITE + "/watch?v=next")
    wait(lambda: js(d, RATE))
    got = state()
    check("the lists work on a fresh page too", got == (False, False, True), got)
    js(d, "window.go('/watch?v=long')")
    got = state()
    check("speed control starts when clicking from an unlisted page to a listed one", got == (True, True, False), got)
    save("v=long", "")
    open_video(d)
    got = state()
    check("plain text works as an entry, an empty list means it works", got == (True, True, True), got)
    save("example.com", "example.com")
    open_video(d)
    got = state()
    check("lists without this site: both stay off", got == (False, False, False), got)
    open_page(d, "options.html")
    d.find_element("id", "restore").click()
    time.sleep(0.5)
    open_video(d)
    got = state()
    check("restore defaults empties the lists: both work again", got == (True, True, True), got)


def switch(d):
    open_page(d, "popup.html")
    if SHOTS:
        d.save_screenshot(str(SHOTS / "popup.png"))
    d.find_element("id", "disable").click()
    time.sleep(0.5)
    check("popup says it is off", "Disabled" in d.find_element("id", "status").text, d.find_element("id", "status").text)
    d.get(ZOO)
    wait(lambda: js(d, RATE))
    time.sleep(3)
    check("off: no bigger player and no speed box",
          js(d, BOX) is None and js(d, PLAYER_H) < js(d, "return innerHeight"), (js(d, BOX), js(d, PLAYER_H)))
    open_page(d, "popup.html")
    button = d.find_element("id", "enable")
    wait(button.is_displayed)
    check("popup offers Enable after a visit", button.is_displayed(), button.get_attribute("outerHTML"))
    button.click()
    time.sleep(0.5)
    open_video(d, ZOO)
    full = js(d, "return innerHeight")
    wait(lambda: js(d, PLAYER_H) == full)
    check("on again: both are back", js(d, BOX) is not None and js(d, PLAYER_H) == full, (js(d, BOX), js(d, PLAYER_H)))


GROUPS = {f.__name__: f for f in (keys, carry, carry_browse, autoplay, player, narrow, settings, pages, switch)}
if __name__ == "__main__":
    name = sys.argv[1]
    driver = start(700 if name == "narrow" else 1400)
    try:
        GROUPS[name](driver)
    except Exception as e:
        check(f"{name} ran to the end", False, repr(e)[:300])
        if SHOTS:
            driver.save_screenshot(str(SHOTS / f"{name}-error.png"))
    finally:
        driver.quit()
    sys.exit(bool(failed))
