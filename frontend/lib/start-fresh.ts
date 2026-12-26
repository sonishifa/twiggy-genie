/**
 * Loads a page from scratch when someone signs in or out. Next.js otherwise keeps
 * earlier pages hidden in the browser, along with passwords and another user's data.
 */
export function startFresh(path: "/" | "/chat") {
  sessionStorage.clear();
  window.location.assign(path);
}
