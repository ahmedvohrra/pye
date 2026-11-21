// Optional basic-auth gate in front of the scoreboard site.
// Open while SCOREBOARD_PASSWORD is unset (Ahmed, 2026-11-12: no password for
// now; the page holds totals only, no lead names or phones). Set
// SCOREBOARD_USER and SCOREBOARD_PASSWORD in Vercel and redeploy to lock it.
export const config = { matcher: '/(.*)' };

export default function middleware(request) {
  const user = process.env.SCOREBOARD_USER;
  const pass = process.env.SCOREBOARD_PASSWORD;
  if (!pass) {
    return; // open
  }
  const header = request.headers.get('authorization') || '';
  const [scheme, encoded] = header.split(' ');
  if (scheme === 'Basic' && encoded) {
    const decoded = atob(encoded);
    const i = decoded.indexOf(':');
    if (decoded.slice(0, i) === user && decoded.slice(i + 1) === pass) {
      return; // let the static page through
    }
  }
  return new Response('Sign in to see the Pye scoreboard.', {
    status: 401,
    headers: { 'WWW-Authenticate': 'Basic realm="Pye scoreboard", charset="UTF-8"' },
  });
}
