// Where LA Rain's data server lives.
// Local dev (page served by server.py itself): same origin.
// GitHub Pages: the deployed data server. Set DATA_SERVER once it is up, e.g. "https://api.larain.example".
(() => {
  const DATA_SERVER = "https://api.larain.info";
  window.LARAIN_API = location.hostname.endsWith("github.io") ? DATA_SERVER : "";
  // Our own data server (server/coast_server.py in this repo): measured
  // NDBC buoy swell, NWS surf zone summary, runoff engine. Empty until it
  // is deployed; when set, the Surf tab prefers it and labels buoy cards.
  window.SOCAL_API = "";
})();
