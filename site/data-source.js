// WINPULSE: i dati in /data/ si leggono direttamente da GitHub (branch winpulse-web), così ogni
// aggiornamento automatico è subito online senza rifare il sito su Cloudflare.
// Se GitHub non risponde, si usa la copia pubblicata insieme al sito. Le funzioni del sito non cambiano.
(() => {
  const RAW = "https://raw.githubusercontent.com/ciro988/analisi-quote-app/winpulse-web/site/data/";
  const nativeFetch = window.fetch.bind(window);
  window.WINPULSE_DATA_RAW = RAW;
  window.fetch = function (input, init) {
    try {
      const isUrl = typeof input === "string" || input instanceof URL;
      const method = String((init && init.method) || "GET").toUpperCase();
      if (isUrl && method === "GET") {
        const url = new URL(String(input), location.href);
        if (url.origin === location.origin && url.pathname.startsWith("/data/")) {
          const remote = RAW + url.pathname.slice("/data/".length);
          return nativeFetch(remote, init)
            .then(response => response.ok ? response : nativeFetch(input, init))
            .catch(error => {
              if (init && init.signal && init.signal.aborted) throw error;
              return nativeFetch(input, init);
            });
        }
      }
    } catch {}
    return nativeFetch(input, init);
  };
})();
