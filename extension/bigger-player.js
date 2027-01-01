// Bigger player: the video fills the window without fullscreen. The top bar hides until hovered,
// and the title, channel and buttons sit below the fold. Alt+B turns it on/off for the tab.
(() => {
  'use strict';

  const CONFIG = {
    autoTheater: true,  // switch to theater (wide) mode once per tab so the player can use the full width
    revealZonePx: 8,    // height of the invisible strip at the top that brings the top bar back
    hideDelayMs: 300,   // how long the top bar stays after the mouse leaves it
    toggleKey: 'b',     // Alt+B turns the whole script on/off for this tab
  };

  const ON = 'ytbp-on';
  let allowed = false; // the add-on's Enable/Disable switch, read from storage below
  let pages = ''; // the settings' list of pages for the bigger player; empty means all of YouTube
  let enabled = true;
  let theaterForced = false;

  const css = `
    /* --- top bar: hidden, slides back in on hover or while the search box has focus --- */
    html.${ON} #masthead-container.ytd-app {
      transform: translateY(-100%);
      transition: transform .18s ease;
    }
    html.${ON} #masthead-container.ytd-app:focus-within,
    html.${ON}.ytbp-show #masthead-container.ytd-app {
      transform: none;
    }
    /* invisible strip on the top edge, above the player, that brings the bar back */
    #ytbp-reveal {
      display: none;
      position: fixed;
      left: 0; right: 0; top: 0;
      height: ${CONFIG.revealZonePx}px;
      z-index: 2147483647;
    }
    html.${ON}:not(.ytbp-show) #ytbp-reveal { display: block; }
    /* the page no longer reserves room for the top bar */
    html.${ON} #page-manager.ytd-app {
      margin-top: 0 !important;
    }

    /* --- theater mode: player takes the whole window height; info starts below the fold --- */
    html.${ON} ytd-watch-flexy[theater] #full-bleed-container,
    html.${ON} ytd-watch-flexy[full-bleed-player] #full-bleed-container {
      height: 100vh !important;
      max-height: 100vh !important;
      min-height: 0 !important;
    }

  `;

  function injectStyle() {
    if (document.getElementById('ytbp-style')) return;
    const style = document.createElement('style');
    style.id = 'ytbp-style';
    style.textContent = css;
    (document.head || document.documentElement).appendChild(style);
  }

  // Show the bar when the mouse reaches the top edge; hide it a moment after the mouse leaves it.
  let hideTimer;
  function setShown(show) {
    clearTimeout(hideTimer);
    document.documentElement.classList.toggle('ytbp-show', show);
  }
  function wireReveal() {
    if (!document.body || document.getElementById('ytbp-reveal')) return;
    const zone = document.createElement('div');
    zone.id = 'ytbp-reveal';
    zone.addEventListener('mouseenter', () => setShown(true));
    document.body.appendChild(zone);
  }
  document.addEventListener('mouseover', (e) => {
    if (!document.documentElement.classList.contains('ytbp-show')) return;
    const bar = document.getElementById('masthead-container');
    const inBar = bar && bar.contains(e.target);
    // the search suggestions dropdown lives outside the bar; keep the bar while it is open
    const inSuggest = e.target.closest && e.target.closest('.ytSearchboxComponentSuggestionsContainer, .sbdd_a, .gstl_50');
    if (inBar || inSuggest) clearTimeout(hideTimer);
    else { clearTimeout(hideTimer); hideTimer = setTimeout(() => setShown(false), CONFIG.hideDelayMs); }
  }, true);

  const isWatch = () => location.pathname === '/watch';
  const isOn = () => allowed && enabled && isWatch() && worksOn(pages, location.href);

  // The player measures its container in JS; nudge it to re-measure after we change sizes.
  function relayout() {
    requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
    setTimeout(() => window.dispatchEvent(new Event('resize')), 400);
  }

  let theaterTimer;
  function ensureTheater() {
    if (!CONFIG.autoTheater || theaterForced) return;
    clearInterval(theaterTimer); // one loop at a time: two would click the button on and off
    let tries = 0;
    const timer = theaterTimer = setInterval(() => {
      if (!isOn()) { clearInterval(timer); return; }
      const flexy = document.querySelector('ytd-watch-flexy');
      const btn = document.querySelector('.ytp-size-button');
      if (flexy && btn) {
        if (flexy.hasAttribute('theater')) {
          clearInterval(timer);
          theaterForced = true; // only once per tab, so leaving theater with "t" sticks
          relayout();
          return;
        }
        btn.click(); // ignored while YouTube is still starting up, so check again on the next tick
      }
      if (++tries > 20) clearInterval(timer);
    }, 500);
  }

  function apply() {
    if (!document.documentElement) return; // too early: DOMContentLoaded will call again
    injectStyle();
    wireReveal();
    const on = isOn();
    document.documentElement.classList.toggle(ON, on);
    if (!on) setShown(false);
    if (on) ensureTheater();
    relayout();
  }

  document.addEventListener('keydown', (e) => {
    if (!allowed || !e.altKey || e.ctrlKey || e.metaKey || e.key.toLowerCase() !== CONFIG.toggleKey) return;
    e.preventDefault();
    e.stopPropagation();
    enabled = !enabled;
    apply();
  }, true);

  // YouTube is a single-page app: re-check on every in-app navigation.
  window.addEventListener('yt-navigate-finish', apply);
  window.addEventListener('popstate', apply);
  document.addEventListener('DOMContentLoaded', apply, { once: true });
  chrome.storage.sync.get({ enabled: true, playerPages: '' }, (s) => {
    allowed = s.enabled;
    pages = s.playerPages;
    apply();
  });
})();
