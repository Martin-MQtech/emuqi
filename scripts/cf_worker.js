export default {
  async fetch(request, env) {
    if (request.method !== "GET" && request.method !== "HEAD") {
      return new Response("Method Not Allowed", {
        status: 405,
        headers: { Allow: "GET, HEAD" },
      });
    }

    const url = new URL(request.url);
    const { pathname, search } = url;

    // 1. Directory trailing slash -> serve directory index.html without stripping .html elsewhere.
    // Check `status !== 404` (NOT `=== 200`) so 304 Not Modified (If-None-Match) and 206 pass through.
    if (pathname.endsWith("/")) {
      const idxUrl = new URL(pathname + "index.html" + search, url.origin);
      const idxResp = await env.ASSETS.fetch(new Request(idxUrl.toString(), request));
      if (idxResp.status !== 404) {
        return idxResp;
      }
    }

    // 2. Delegate exact static files, _redirects (301s), and _headers to Static Assets.
    const resp = await env.ASSETS.fetch(request);
    if (resp.status !== 404) {
      return resp;
    }

    // 3. Apache mod_dir parity: redirect /dir -> /dir/ (301) if /dir/index.html exists.
    const lastSegment = pathname.split("/").pop() || "";
    if (!pathname.endsWith("/") && lastSegment && !lastSegment.includes(".")) {
      const probeUrl = new URL(pathname + "/index.html" + search, url.origin);
      const probeResp = await env.ASSETS.fetch(new Request(probeUrl.toString(), { method: "HEAD" }));
      if (probeResp.status !== 404) {
        return Response.redirect(url.origin + pathname + "/" + search, 301);
      }
    }

    // 4. True 404 -> serve custom /404.html with HTTP 404 status and _headers preserved.
    const notFoundUrl = new URL("/404.html", url.origin);
    const notFoundResp = await env.ASSETS.fetch(
      new Request(notFoundUrl.toString(), { method: request.method })
    );
    if (notFoundResp.status === 200) {
      return new Response(request.method === "HEAD" ? null : notFoundResp.body, {
        status: 404,
        statusText: "Not Found",
        headers: new Headers(notFoundResp.headers),
      });
    }

    return resp;
  },
};
