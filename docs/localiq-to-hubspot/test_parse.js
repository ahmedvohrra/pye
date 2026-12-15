// node test_parse.js  -- checks the parser on the line layout of real LocaliQ emails (Dec 14-15, 2026).
const assert = require('assert');
const { parseLocaliq } = require('./parse.js');
const div = a => a.map(s => `<div>${s}</div>`).join('');

const sms = parseLocaliq('You have a new SMS message', div([
  'You have a new SMS message', 'SMS Messages', 'Dumar Hemingway', '<a class="phone" href="tel:+19806776119">+19806776119</a>',
  '<p>"This conversation is currently being assisted by AI. Message: What&rsquo;s months cost after 60 days"</p>',
  'December 15, 2026 10:20:12 AM CST', 'SMS Origination']), 'software@localiq.com');
assert.strictEqual(sms.kind, 'Text'); assert.strictEqual(sms.phone10, '9806776119');
assert.strictEqual(sms.first, 'Dumar'); assert.strictEqual(sms.last, 'Hemingway');
assert.strictEqual(sms.message, "What's months cost after 60 days");

const call = parseLocaliq('Call from (209) 662-4958 (8 minutes) via TT | Pye POS | POS Systems (New)', div([
  'You have a new lead', 'Call Recording for Pye POS', 'Jaime Parga Aleman', '<a href="#"> +12096624958 </a>',
  'December 15, 2026', '11:38 AM CST', '8 minutes', 'Call Duration', 'Paid Unknown', 'Origination']), 'software@localiq.com');
assert.strictEqual(call.kind, 'Call'); assert.strictEqual(call.phoneE164, '+12096624958');
assert.strictEqual(call.name, 'Jaime Parga Aleman'); assert.strictEqual(call.duration, '8 minutes');
assert.strictEqual(call.when, 'December 15, 2026 11:38 AM CST');

const smsForm = parseLocaliq('Form Submission via Social (New)', div([
  'You have a new lead', 'Form Submission for Pye POS', 'Billy Coston', '<a href="#"> 2053650822 </a>',
  'December 14, 2026', '06:49 PM CST', 'Organic Social', 'Origination', 'Details', 'Name', 'Billy Coston',
  'Work Phone', '2053650822', 'Page Post Url', 'https://freemiumleadsservice.localiq.com/leads/form-post/sms/x']), 'software@localiq.com');
assert.strictEqual(smsForm.kind, 'Form'); assert.strictEqual(smsForm.skip, false); assert.strictEqual(smsForm.phone10, '2053650822');

const webForm = parseLocaliq('Form Submission via Social (New)', div([
  'Santy Luangpraseuth', '8064331769', 'Name', 'Santy Luangpraseuth', 'Email', 'san@example.com',
  'Page Post Url', 'https://vohru-n8n.duckdns.org/webhook/pye-trial']), 'software@localiq.com');
assert.strictEqual(webForm.skip, true);

assert.strictEqual(parseLocaliq('Your daily performance report for Pye POS', '', 'software@localiq.com').skip, true);
assert.strictEqual(parseLocaliq('You have a new SMS message', '', 'someone@evil.com').skip, true);
console.log('all parser checks pass');
