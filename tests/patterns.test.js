// How the two page lists are read. Run: node tests/patterns.test.js
const assert = require("node:assert");
const fs = require("node:fs");
const src = fs.readFileSync(__dirname + "/../extension/patterns.js", "utf8");
const load = (hostname) =>
  new Function("location", src + "; return { parsePattern, worksOn, MOVES_WITHOUT_LOADING };")({ hostname });
const { parsePattern, worksOn } = load("www.youtube.com");

// empty: everywhere
for (const empty of ["", "  \n\n "]) assert(worksOn(empty, "https://www.youtube.com/watch?v=a") && worksOn(empty, "https://vimeo.com/1"));
// filled: only there
const list = "/^https:\\/\\/([a-z]+\\.)?youtube\\.com\\//i\n\n  vimeo.com  \n/(/\n/^https:\\/\\/ted\\.com\\//gi";
for (const url of ["https://www.youtube.com/", "https://youtube.com/", "https://vimeo.com/1", "https://TED.com/talks",
  "https://TED.com/talks"]) assert(worksOn(list, url), url);
for (const url of ["https://notyoutube.com/", "https://vimeoxcom/", "https://example.com/"]) assert(!worksOn(list, url), url);
assert.throws(() => parsePattern("/(/"));
for (const [host, moves] of [["www.youtube.com", true], ["youtube.com", true], ["notyoutube.com", false]])
  assert.equal(load(host).MOVES_WITHOUT_LOADING, moves);
console.log("PASS patterns");
