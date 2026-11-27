// faktury.specai.cz – veřejný generátor faktur. Worker jen servíruje statické soubory, žádná data nepřijímá ani neukládá.
import HTML from "./index.html";
import APP from "./app.js.txt";
import PDFMAKE from "../lib/pdfmake.min.js.txt";
import VFS from "../lib/vfs_fonts.js.txt";

const SEC = {
  "x-content-type-options": "nosniff",
  "referrer-policy": "strict-origin-when-cross-origin",
  "x-frame-options": "DENY",
  "permissions-policy": "camera=(), microphone=(), geolocation=()",
};
// Cloudflare Web Analytics (zapnuté na zóně, bez cookies, měří jen návštěvy – data formuláře neodcházejí) je povolené.
const CSP = "default-src 'none'; script-src 'self' https://static.cloudflareinsights.com; style-src 'self' 'unsafe-inline' https://ucet.specai.cz; font-src https://ucet.specai.cz; img-src 'self' data:; connect-src 'self' https://cloudflareinsights.com; form-action 'none'; frame-ancestors 'none'; base-uri 'none'";

const FILES = {
  "/": [HTML, "text/html; charset=utf-8", "no-cache"],
  "/app.js": [APP, "text/javascript; charset=utf-8", "no-cache"],
  "/lib/pdfmake.min.js": [PDFMAKE, "text/javascript; charset=utf-8", "public, max-age=604800"],
  "/lib/vfs_fonts.js": [VFS, "text/javascript; charset=utf-8", "public, max-age=604800"],
  "/robots.txt": ["User-agent: *\nAllow: /\nSitemap: https://faktury.specai.cz/sitemap.xml\n", "text/plain; charset=utf-8", "public, max-age=86400"],
  "/sitemap.xml": [`<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://faktury.specai.cz/</loc></url></urlset>\n`, "application/xml", "public, max-age=86400"],
};

export default {
  async fetch(request) {
    const url = new URL(request.url);
    if (request.method !== "GET" && request.method !== "HEAD") return new Response("Method Not Allowed", { status: 405, headers: { allow: "GET, HEAD", ...SEC } });
    const f = FILES[url.pathname === "/index.html" ? "/" : url.pathname];
    if (!f) return new Response("Nenalezeno", { status: 404, headers: { "content-type": "text/plain; charset=utf-8", ...SEC } });
    const headers = { "content-type": f[1], "cache-control": f[2], ...SEC };
    if (f[1].startsWith("text/html")) headers["content-security-policy"] = CSP;
    return new Response(request.method === "HEAD" ? null : f[0], { headers });
  },
};
