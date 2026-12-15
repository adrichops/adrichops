export async function onRequest(context) {
  const url = new URL(context.request.url);
  // Keep retired hunt links and cached clients from reaching any site functionality.
  if (url.pathname === "/birthday-hunt" || url.pathname.startsWith("/birthday-hunt/")) {
    return new Response("The birthday hunt has ended.", {
      status: 410,
      headers: {"content-type": "text/plain; charset=utf-8", "cache-control": "no-store", "x-robots-tag": "noindex"},
    });
  }
  const retiredSections = new Set([
    "blog", "posts", "post", "guides", "reviews", "recommendations", "tool-finder",
    "knife-finder", "kit-builder", "kit", "roll", "build-roll", "whats-in-my-roll",
    "shops", "explore", "disclosure", "maker-spotlight"
  ]);
  const section = url.pathname.split("/")[1].replace(/\.html$/, "");
  const retiredData = new Set(["posts", "products", "finder", "finder-research", "kit-items", "roll-items", "recommended-shops", "post-images"]);
  const isRetiredData = url.pathname.startsWith("/data/") && retiredData.has(url.pathname.split("/").pop().replace(/\.json$/, ""));
  const retiredApi = /^\/api\/(newsletter|feedback)\/?$/.test(url.pathname);
  if (retiredSections.has(section) || isRetiredData || retiredApi) {
    const headers = { "cache-control": "no-store", "x-robots-tag": "noindex" };
    if (isRetiredData || retiredApi || context.request.method !== "GET") {
      return new Response("This section has closed.", { status: 410, headers });
    }
    const page = await context.env.ASSETS.fetch(new URL("/retired.html", url));
    return new Response(page.body, { status: 410, headers: { ...headers, "content-type": "text/html; charset=utf-8" } });
  }
  const blocked =
    url.pathname === "/scripts/birthday-selfie-migration.sql" ||
    url.pathname === "/scripts/check-birthday.cjs" ||
    url.pathname === "/scripts/birthday-schema.sql" ||
    url.pathname === "/editing-guide" ||
    url.pathname === "/editing-guide/" ||
    url.pathname === "/editing-guide.html" ||
    url.pathname.startsWith("/editing-guide/") ||
    url.pathname === "/.private" ||
    url.pathname === "/.private/" ||
    url.pathname.startsWith("/.private/");

  if (blocked) {
    return new Response("Not found", {
      status: 404,
      headers: {
        "content-type": "text/plain; charset=utf-8",
        "cache-control": "no-store",
        "x-robots-tag": "noindex",
      },
    });
  }

  return context.next();
}
