const MAX_RFQ_BYTES = 16 * 1024;
const ALLOWED_ORIGINS = new Set([
  "https://www.emuqi.com",
  "https://emuqi.com",
]);
const LOCAL_ORIGIN_RE = /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/;
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const RESEND_API_URL = "https://" + "api.resend.com/emails";

function getCorsHeaders(request) {
  const origin = request.headers.get("Origin") || "";
  let allowOrigin = "https://www.emuqi.com";
  if (ALLOWED_ORIGINS.has(origin) || LOCAL_ORIGIN_RE.test(origin)) {
    allowOrigin = origin;
  }
  return {
    "Access-Control-Allow-Origin": allowOrigin,
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Vary": "Origin",
  };
}

function jsonResponse(body, status, corsHeaders, extraHeaders = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
      ...corsHeaders,
      ...extraHeaders,
    },
  });
}

function generateTicketId() {
  const now = new Date();
  const y = String(now.getUTCFullYear());
  const m = String(now.getUTCMonth() + 1).padStart(2, "0");
  const d = String(now.getUTCDate()).padStart(2, "0");
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
  let suffix = "";
  const bytes = new Uint8Array(6);
  if (globalThis.crypto && typeof globalThis.crypto.getRandomValues === "function") {
    globalThis.crypto.getRandomValues(bytes);
    for (let i = 0; i < 6; i++) {
      suffix += alphabet[bytes[i] % alphabet.length];
    }
  } else {
    for (let i = 0; i < 6; i++) {
      suffix += alphabet[Math.floor(Math.random() * alphabet.length)];
    }
  }
  return `RFQ-${y}${m}${d}-${suffix}`;
}

function escapeHtml(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function buildEmailBodies(ticketId, payload) {
  const rows = [
    ["Ticket ID", ticketId],
    ["Name", payload.name || ""],
    ["Email", payload.email || ""],
    ["Company", payload.company || ""],
    ["WhatsApp / Phone", payload.phone || ""],
    ["Interest / Category", payload.interest || ""],
    ["Message", payload.message || ""],
  ];

  if (payload.fields && typeof payload.fields === "object") {
    for (const [k, v] of Object.entries(payload.fields)) {
      const sv = String(v ?? "").trim();
      if (!sv) continue;
      if (["name", "email", "company", "phone", "interest", "message"].includes(k.toLowerCase())) continue;
      rows.push([k, sv]);
    }
  }

  rows.push(
    ["Form ID", payload.formId || ""],
    ["Page Title", payload.pageTitle || ""],
    ["Page URL", payload.pageUrl || ""],
    ["Referrer", payload.referrer || ""],
    ["Submitted At", payload.submittedAt || new Date().toISOString()]
  );

  const nonEmpty = rows.filter(([, v]) => String(v).trim() !== "");
  const textBody = nonEmpty.map(([k, v]) => `${k}: ${v}`).join("\n");
  const htmlRows = nonEmpty
    .map(
      ([k, v]) =>
        `<tr><td style="padding:8px 12px;border:1px solid #e2e8f0;background:#f8fafc;font-weight:600;color:#0a1628;white-space:nowrap">${escapeHtml(k)}</td><td style="padding:8px 12px;border:1px solid #e2e8f0;color:#334155;white-space:pre-wrap">${escapeHtml(v)}</td></tr>`
    )
    .join("");
  const htmlBody = `<div style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;max-width:680px;margin:0 auto">
  <h2 style="color:#0a1628;margin:0 0 12px">MUQI Tech B2B Inquiry (${escapeHtml(ticketId)})</h2>
  <table style="width:100%;border-collapse:collapse;font-size:14px">${htmlRows}</table>
</div>`;

  return { textBody, htmlBody };
}

async function handleRfqApi(request, env) {
  const corsHeaders = getCorsHeaders(request);

  if (request.method === "OPTIONS") {
    return new Response(null, { status: 204, headers: corsHeaders });
  }

  if (request.method !== "POST") {
    return jsonResponse(
      { ok: false, error: "Method Not Allowed" },
      405,
      corsHeaders,
      { Allow: "POST, OPTIONS" }
    );
  }

  const contentLength = parseInt(request.headers.get("Content-Length") || "0", 10);
  if (Number.isFinite(contentLength) && contentLength > MAX_RFQ_BYTES) {
    return jsonResponse({ ok: false, error: "Payload too large (max 16 KB)" }, 413, corsHeaders);
  }

  let rawText = "";
  try {
    rawText = await request.text();
  } catch {
    return jsonResponse({ ok: false, error: "Unable to read request body" }, 400, corsHeaders);
  }

  if (new TextEncoder().encode(rawText).length > MAX_RFQ_BYTES) {
    return jsonResponse({ ok: false, error: "Payload too large (max 16 KB)" }, 413, corsHeaders);
  }

  let payload;
  try {
    payload = JSON.parse(rawText);
  } catch {
    return jsonResponse({ ok: false, error: "Invalid JSON payload" }, 400, corsHeaders);
  }

  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    return jsonResponse({ ok: false, error: "JSON object required" }, 400, corsHeaders);
  }

  // Anti-spam honeypot check (silent drop)
  const hpGotcha = String(payload._gotcha ?? "").trim();
  const hpWebsite = String(payload.website_hp ?? "").trim();
  const hpCompany = String(payload.company_website_hp ?? "").trim();
  if (hpGotcha || hpWebsite || hpCompany) {
    return jsonResponse({ ok: true, id: "RFQ-SPAM-DROP" }, 200, corsHeaders);
  }

  const email = String(payload.email ?? "").trim();
  const name = String(payload.name ?? "").trim();
  const company = String(payload.company ?? "").trim();
  const message = String(payload.message ?? "").trim();

  if (!EMAIL_RE.test(email) || (!name && !company && !message)) {
    return jsonResponse(
      {
        ok: false,
        error: "A valid email and at least one of name, company, or message are required.",
      },
      400,
      corsHeaders
    );
  }

  const ticketId = generateTicketId();
  const hasResend = Boolean(env && env.RESEND_API_KEY);
  const hasWebhook = Boolean(env && env.RFQ_WEBHOOK_URL);

  if (!hasResend && !hasWebhook) {
    return jsonResponse(
      {
        ok: false,
        fallback: "mailto",
        code: "BACKEND_NOT_CONFIGURED",
        ticketId,
      },
      503,
      corsHeaders
    );
  }

  const { textBody, htmlBody } = buildEmailBodies(ticketId, payload);
  const subject = `[${ticketId}] MUQI B2B Inquiry: ${company || name || "Website Lead"}`;
  const delivery = [];
  const errors = [];

  if (hasResend) {
    try {
      const resendResp = await fetch(RESEND_API_URL, {
        method: "POST",
        headers: {
          "Authorization": `Bearer ${env.RESEND_API_KEY}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          from: env.RFQ_FROM_EMAIL || "MUQI RFQ <rfq@emuqi.com>",
          to: [env.RFQ_TO_EMAIL || "muqizb@gmail.com"],
          reply_to: email,
          subject,
          text: textBody,
          html: htmlBody,
        }),
      });
      if (resendResp.ok) {
        delivery.push("resend");
      } else {
        errors.push(`resend:${resendResp.status}`);
      }
    } catch (err) {
      errors.push(`resend:${err && err.message ? err.message : "error"}`);
    }
  }

  if (hasWebhook) {
    try {
      const whResp = await fetch(env.RFQ_WEBHOOK_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ticketId,
          subject,
          email,
          name,
          company,
          message,
          phone: payload.phone || "",
          interest: payload.interest || "",
          fields: payload.fields || {},
          pageUrl: payload.pageUrl || "",
          pageTitle: payload.pageTitle || "",
          referrer: payload.referrer || "",
          formId: payload.formId || "",
          submittedAt: payload.submittedAt || new Date().toISOString(),
        }),
      });
      if (whResp.ok) {
        delivery.push("webhook");
      } else {
        errors.push(`webhook:${whResp.status}`);
      }
    } catch (err) {
      errors.push(`webhook:${err && err.message ? err.message : "error"}`);
    }
  }

  if (delivery.length > 0) {
    return jsonResponse({ ok: true, ticketId, delivery }, 200, corsHeaders);
  }

  return jsonResponse(
    {
      ok: false,
      fallback: "mailto",
      code: "UPSTREAM_DELIVERY_FAILED",
      ticketId,
      errors,
    },
    502,
    corsHeaders
  );
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const { pathname, search } = url;

    // 0. Serverless RFQ endpoint (/api/rfq) before GET/HEAD static-asset gate.
    if (pathname === "/api/rfq") {
      return handleRfqApi(request, env);
    }

    if (request.method !== "GET" && request.method !== "HEAD") {
      return new Response("Method Not Allowed", {
        status: 405,
        headers: { Allow: "GET, HEAD" },
      });
    }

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
