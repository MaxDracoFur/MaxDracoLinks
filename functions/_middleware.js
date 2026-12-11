// One canonical host: www.maxdraco.com -> 301 https://maxdraco.com (same path + query),
// and /dictionary/... -> 301 /wiki/... (renamed 2026-12-11).
// Card seo-titles-dupes-404. Static assets skip this (public/_routes.json excludes them),
// so it only runs for pages and /api/*.
export async function onRequest ({ request, next }) {
  const url = new URL(request.url)
  if (url.hostname === 'www.maxdraco.com') {
    url.hostname = 'maxdraco.com'
    url.protocol = 'https:'
    url.port = ''
    return Response.redirect(url.toString(), 301)
  }
  // Max 2026-12-11: "I don't think we need an about page". Old links land on the home page.
  if (url.pathname === '/about' || url.pathname === '/about/') {
    url.pathname = '/'
    url.protocol = 'https:'
    url.port = ''
    return Response.redirect(url.toString(), 301)
  }
  // Max 2026-12-11: the dictionary is now the wiki. Same pages, new prefix; old links keep working.
  if (url.pathname === '/dictionary' || url.pathname.startsWith('/dictionary/')) {
    url.pathname = '/wiki' + url.pathname.slice('/dictionary'.length)
    url.protocol = 'https:'
    url.port = ''
    return Response.redirect(url.toString(), 301)
  }
  return next()
}
