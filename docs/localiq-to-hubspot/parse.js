// n8n Code node "Parse LocaliQ email" (mode: Run Once for Each Item).
// Input: one Outlook message from the Microsoft Outlook Trigger.
// Output: {skip:true} or {kind, name, first, last, phone10, phoneE164, email, message, when, emailId}
// Kept as a plain function so `node test_parse.js` can check it on real samples.

function toLines(html) {
  return String(html || '')
    .replace(/<style[\s\S]*?<\/style>/gi, '')
    .replace(/<br\s*\/?>/gi, '\n')
    .replace(/<\/(div|p|td|tr|a|li|h\d)>/gi, '\n')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&quot;/g, '"')
    .replace(/&#39;|&rsquo;|&#8217;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>')
    .split('\n').map(s => s.replace(/\s+/g, ' ').trim()).filter(Boolean);
}

function digits10(s) {
  const d = String(s || '').replace(/\D/g, '');
  if (d.length === 11 && d[0] === '1') return d.slice(1);
  return d.length === 10 ? d : '';
}

function after(lines, label) {
  const i = lines.findIndex(l => l.toLowerCase() === label.toLowerCase());
  return i >= 0 && i + 1 < lines.length ? lines[i + 1] : '';
}

function parseLocaliq(subject, html, sender) {
  subject = String(subject || '');
  if (!/localiq\.com$/i.test(String(sender || 'software@localiq.com'))) return { skip: true, why: 'not LocaliQ' };
  let kind = '';
  if (/new SMS message/i.test(subject)) kind = 'Text';
  else if (/^Call from/i.test(subject)) kind = 'Call';
  else if (/^Form Submission/i.test(subject)) kind = 'Form';
  else return { skip: true, why: 'other LocaliQ email: ' + subject };

  const lines = toLines(html);
  // First line that is a US phone (+1XXXXXXXXXX, (XXX) XXX-XXXX or 10 digits) is the lead's phone.
  const pIdx = lines.findIndex(l => /^\+?1?[\s(.-]*\d{3}[\s).-]*\d{3}[\s.-]*\d{4}$/.test(l));
  let phone10 = pIdx >= 0 ? digits10(lines[pIdx]) : '';
  if (!phone10 && kind === 'Call') phone10 = digits10((subject.match(/\(?\d{3}\)?[\s.-]*\d{3}[\s.-]*\d{4}/) || [''])[0]);
  if (!phone10) return { skip: true, why: 'no US phone found', kind };

  // Name: the line just before the phone, unless it is a header line.
  let name = pIdx > 0 ? lines[pIdx - 1] : '';
  if (/new lead|for pye pos|sms messages|you have a new/i.test(name)) name = '';
  if (kind === 'Form') name = after(lines, 'Name') || after(lines, 'Your Name') || name;
  const parts = name.split(' ').filter(Boolean);
  const first = parts[0] || '';
  const last = parts.slice(1).join(' ');

  let message = '';
  const m = lines.join(' ').match(/Message:\s*([\s\S]*?)"?\s*(January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}/);
  if (m) message = m[1].replace(/"\s*$/, '').trim();
  let duration = '';
  if (kind === 'Call') duration = (lines.find(l => /^\d+ minutes?$|^\d+ seconds?$/i.test(l)) || '');
  const email = kind === 'Form' ? (after(lines, 'Email').match(/[^\s@]+@[^\s@]+\.[^\s@]+/) || [''])[0].toLowerCase() : '';
  const pageUrl = kind === 'Form' ? after(lines, 'Page Post Url') : '';
  // Website /ads/ form fills already reach HubSpot through n8n "Pye - LP trial form". Skip those copies.
  if (kind === 'Form' && /\/webhook\/pye-trial/.test(pageUrl)) return { skip: true, why: 'website form, already in HubSpot', kind };

  const dateLine = lines.find(l => /^(January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}/.test(l)) || '';
  const timeLine = lines.find(l => /^\d{1,2}:\d{2}(:\d{2})? ?[AP]M [A-Z]{2,4}$/.test(l)) || '';
  return {
    skip: false, kind, name, first, last, phone10, phoneE164: '+1' + phone10,
    email, message, duration, when: (dateLine + ' ' + timeLine).trim(),
  };
}

// ---- n8n entry point (ignored by node when required from the test) ----
if (typeof $input !== 'undefined') {
  const j = $input.item.json;
  const html = (j.body && j.body.content) || j.bodyHtml || j.html || '';
  const sender = (j.from && j.from.emailAddress && j.from.emailAddress.address) || j.sender || '';
  const out = parseLocaliq(j.subject, html, sender);
  out.emailId = j.id || '';
  out.receivedAt = j.receivedDateTime || new Date().toISOString();
  return { json: out };
}
if (typeof module !== 'undefined') module.exports = { parseLocaliq, toLines, digits10 };
