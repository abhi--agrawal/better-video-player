// The two lists of pages in the settings, one for the speed control and one for the bigger player.
// Empty: works everywhere. Filled: works only on the listed pages. One entry per line, either plain
// text that the page's address contains, or a regex written as /pattern/flags.

// Here a click changes the address without loading a new page, so the list is checked again each time.
const MOVES_WITHOUT_LOADING = /(^|\.)youtube\.com$/.test(location.hostname);

// Gives a RegExp, or null for an empty line. Throws if the regex is not valid.
function parsePattern(line) {
  line = line.trim();
  if (!line) return null;
  const regex = line.match(/^\/(.+)\/([a-z]*)$/i);
  if (regex) return new RegExp(regex[1], regex[2].replace(/[gy]/g, "")); // g and y would make test() skip matches
  return new RegExp(line.replace(/[|\\{}()[\]^$+*?.]/g, "\\$&"));
}

function listMatches(list, url) {
  return list.split("\n").some((line) => {
    try {
      const pattern = parsePattern(line);
      return pattern !== null && pattern.test(url);
    } catch (e) {
      return false; // the settings page refuses these, so this is only a safety net
    }
  });
}

function worksOn(list, url) {
  return !list.trim() || listMatches(list, url);
}
