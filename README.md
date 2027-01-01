# Better Video Player

A Firefox add-on with two parts:

- **Bigger player:** the video fills the window without fullscreen. The top bar hides until the mouse reaches the top
  edge, and the title and buttons sit below the video. Alt+B turns it on or off for the tab.
- **Speed control:** all of [Video Speed Controller](https://github.com/codebicycle/videospeed), with the speed carried
  over to the next video. S slower, D faster, R reset, G preferred speed, Z back 10 s, X ahead 10 s, V show/hide the box.
  Keys and values can be changed in the settings (toolbar button, then Settings).

The settings have two lists of pages, one for the speed control and one for the bigger player. An empty list means it
works everywhere; a filled one means it works only there. An entry is a regex such as `/^https:\/\/vimeo\.com\//i`, or
just part of the address. The bigger player only knows YouTube's page, so for it "everywhere" is all of YouTube.

The Enable/Disable button in the toolbar popup covers both parts. Reload the page after using it.

## Try it in Firefox
1. Turn off the bigger player userscript and the separate Video Speed Controller add-on, or everything happens twice.
2. Open `about:debugging#/runtime/this-firefox`, click **Load Temporary Add-on**, and choose
   `\\wsl.localhost\FedoraLinux-44\home\abhi\code\better-video-player\extension\manifest.json`.

Firefox drops a temporary add-on when it closes. To keep it, it has to be signed by Mozilla: upload the packed file at
https://addons.mozilla.org/developers/.

## Pack it
`python3 build.py` writes `dist/better-video-player-<version>.zip`, the file to upload. Raise `version` in
`extension/manifest.json` for every upload.

## Tests
`tests/run.sh` tries the packed add-on in real Firefox on a local stand-in for YouTube (about a minute).
`SITE=youtube tests/run.sh` does the same on YouTube itself. Use that rarely: after many visits Google asks for a robot
check. Mozilla's own checker: `npx web-ext lint -s extension`.

## What differs from Video Speed Controller
Based on commit da0eaad, MIT license in `extension/LICENSE-videospeed.txt`.
- The list in the settings says where it works, not where it is off. It starts empty, so the few sites the original skips
  at first are not skipped. Regexes work (the original took the slashes as text), and on YouTube the list is checked again
  on every move to another video.
- "Remember playback speed" is on by default.
- The speed going back to 1 while a new video loads is no longer saved as the user's speed.
- Switching it off before the first YouTube visit now sticks.
- The speed box is built without `innerHTML`, which Mozilla's checker warns about.
- New names and icons; "About" opens this repo; the "Send feedback" button and the Flash help text are gone.

## License
MIT, see `LICENSE`. The speed control is based on Video Speed Controller, copyright 2014 Ilya Grigorik, also MIT: see
`extension/LICENSE-videospeed.txt`.
