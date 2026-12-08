export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const { pathname, search } = url;

    // 1. Directory trailing slash -> serve directory index.html at 200 without stripping .html elsewhere
    if (pathname.endsWith("/")) {
      const idxUrl = new URL(pathname + "index.html" + search, url.origin);
      const idxResp = await env.ASSETS.fetch(new Request(idxUrl.toString(), request));
      if (idxResp.status === 200) {
        return idxResp;
      }
    }

    // 2. Delegate exact static files, _redirects (301s), _headers, and 404.html to Static Assets
    const resp = await env.ASSETS.fetch(request);
    if (resp.status !== 404) {
      return resp;
    }

    // 3. Apache mod_dir parity: redirect /dir -> /dir/ (301) if /dir/index.html exists
    const lastSegment = pathname.split("/").pop() || "";
    if (!pathname.endsWith("/") && lastSegment && !lastSegment.includes(".")) {
      const probeUrl = new URL(pathname + "/index.html" + search, url.origin);
      const probeResp = await env.ASSETS.fetch(new Request(probeUrl.toString(), { method: "HEAD" }));
      if (probeResp.status === 200) {
        return Response.redirect(url.origin + pathname + "/" + search, 301);
      }
    }

    return resp;
  },
};
