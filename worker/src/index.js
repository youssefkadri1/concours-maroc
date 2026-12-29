// Concours Maroc — restricted fetch relay for emploi-public.ma.
//
// Purpose: emploi-public.ma is unreachable from GitHub Actions (connection
// timeout, IP-range blocking) but opens normally from other networks.
// This Worker fetches ONE fixed listing page per category and streams the
// raw HTML back to GitHub Actions, which parses/merges it with the existing
// tested code. No parsing here: keeps CPU near zero (free plan = 10ms).
//
// Safety: hard allowlist of 3 fixed upstream URLs, no free URL parameter
// (not an open proxy), GET only, shared-secret header required, cookies
// never forwarded, honest User-Agent identifying the project.
// NOT deployed yet — see worker/README.md for owner activation steps.

const UPSTREAM = {
  service_etat:
    "https://www.emploi-public.ma/fr/concours-liste?stat=service_etat&page=1",
  collec:
    "https://www.emploi-public.ma/fr/concours-liste?stat=collec&page=1",
  etab_publics:
    "https://www.emploi-public.ma/fr/concours-liste?stat=etab_publics&page=1",
};

export default {
  async fetch(request, env) {
    if (request.method !== "GET") {
      return new Response("method not allowed", { status: 405 });
    }
    const url = new URL(request.url);
    const match = url.pathname.match(/^\/source\/([a-z_]+)$/);
    const upstream = match ? UPSTREAM[match[1]] : undefined;
    if (!upstream) {
      return new Response("not found", { status: 404 });
    }
    if (!env.FETCH_TOKEN ||
        request.headers.get("x-fetch-token") !== env.FETCH_TOKEN) {
      return new Response("unauthorized", { status: 401 });
    }
    let resp;
    try {
      resp = await fetch(upstream, {
        headers: {
          "user-agent":
            "ConcoursMaroc/1.0 (+https://wadifa.pages.dev; contact via site)",
          "accept": "text/html,application/xhtml+xml",
          "accept-language": "fr,ar;q=0.8",
        },
        redirect: "follow",
      });
    } catch (err) {
      return Response.json(
        { error: "upstream fetch failed", detail: String(err) },
        { status: 502 });
    }
    const headers = new Headers();
    headers.set("content-type",
      resp.headers.get("content-type") || "text/html; charset=utf-8");
    headers.set("x-upstream-status", String(resp.status));
    headers.set("cache-control", "no-store");
    // Stream the body as-is; drop set-cookie and every other header.
    return new Response(resp.body, { status: resp.status, headers });
  },
};
