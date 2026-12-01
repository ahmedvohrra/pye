# mypyepos.com and lp.mypyepos.com health check (2026-11-30)

Read-only checks from outside. Nothing on either site was changed.

## lp.mypyepos.com is hacked (WordPress)

- **79 casino spam posts are published**, listed in the site's own sitemap.
  Full list: `docs/analysis/lp-spam-urls-2026-11-30.txt`.
  Dates (WP REST API): Nov 2025 11, Dec 2025 30, Jan 2026 32, Feb 2026 4,
  May 2026 2. 77 of them have author id 0 (no real user), which points to a
  backdoor or plugin hole rather than a stolen login.
- **Hidden casino links on 2 real pages**, pushed off-screen with
  `position: fixed; top: -4568px; left: -4039px`:
  - /learn-more/ (Speak to Specialist form): casinohappyhugo.fr,
    legzocasino1.de, megamedusacasino-de.com, simsinocasino-france.com, roman-fr.fr
  - /dealer-program-2/: cresus-france.net, kinbet-casino.de.com, millionz-fr.com,
    playamocasinos.de, turbowins-casino.app
- Listing pages (/category/uncategorized/, /author/lpmypyepos/) link out to
  w3n7z2qt.top, cueronet.com, vegashero-swiss.com and more.
- Same content shown to Googlebot and to a browser (no cloaking found).
- The page our emails link to, /quick-service-restaurant/, has no spam itself,
  but its button goes to /learn-more/.

Software seen in page source (old versions are the likely way in):
Elementor 3.22.1, Header Footer Elementor 1.6.36, ElementsKit Lite 3.2.0,
Premium Addons 4.10.34, Contact Form 7 6.0.6, CF7 Multi-Step 2.7.9,
Klaviyo 3.4.3, Gallery Videos 2.4.8, Recent Posts Widget 7.1.1.
Good: wp-login.php is hidden (404), xmlrpc.php and readme.html blocked (403).

## Reputation today: not flagged yet

| Check | lp.mypyepos.com / mypyepos.com |
|---|---|
| Google Safe Browsing | no data (not flagged) |
| SURBL | clean |
| Spamhaus DBL | clean |
| URIBL | clean |
| Bing / Google `site:` casino search | no spam pages shown |

## mypyepos.com (main site and email domain)

- Main site: no spam found on 21 pages. Apache, not the same WordPress.
- SSL: valid, GoDaddy, mypyepos.com to 7 Jan 2027, lp to 17 Feb 2027.
- DNS at GoDaddy. Mail: Microsoft 365 behind Proofpoint (ppe-hosted MX).
- SPF: `v=spf1 a:dispatch-us.ppe-hosted.com include:secureserver.net include:mail.zendesk.com -all`
- **DMARC: none.**
- **DKIM: none found** (no selector1/selector2 for Microsoft 365).
- No HSTS header (minor).

## Fix list for whoever runs the sites

1. Take a full backup, then delete the 79 spam posts and the hidden blocks on
   /learn-more/ and /dealer-program-2/.
2. Find the backdoor: Wordfence or Sucuri server scan, look for unknown PHP
   files in wp-content/uploads and unknown admin users, check wp-config.php
   and .htaccess.
3. Update WordPress core, theme and every plugin; delete unused plugins.
4. Change all WordPress, hosting (cPanel/FTP) and database passwords.
5. Add lp.mypyepos.com to Google Search Console, check Security Issues, and
   submit the cleaned sitemap.
6. For email: add DKIM for Microsoft 365 and a DMARC record (start p=none).
