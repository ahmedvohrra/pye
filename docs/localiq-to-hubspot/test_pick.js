// node test_pick.js -- checks owner choice and Zoom-junk skipping with mock n8n globals.
const assert = require('assert'); const fs = require('fs');
const src = fs.readFileSync(__dirname + '/pick_owner.js', 'utf8');
const sd = {};
function run(lead, results) {
  const f = new Function('$input', '$', '$getWorkflowStaticData', src);
  return f({ item: { json: { results } } }, () => ({ item: { json: lead } }), () => sd).json;
}
const lead = { kind: 'Text', first: 'Billy', last: 'Coston', phoneE164: '+12053650822' };
let r = run(lead, []);
assert.strictEqual(r.isNew, true); assert.strictEqual(r.ownerId, '100156885'); assert.strictEqual(r.body.properties.phone, '+12053650822');
r = run(lead, []); assert.strictEqual(r.ownerId, '100156856');          // next SDR in turn
r = run(lead, [{ id: '9', properties: { firstname: 'Auto Zoom Phone', createdate: '2026-12-15' } }]);
assert.strictEqual(r.isNew, true); assert.strictEqual(r.ownerId, '100156885'); // junk ignored
r = run(lead, [{ id: '5', properties: { firstname: 'James', hubspot_owner_id: '100156856', createdate: '2026-12-15', pye_localiq_lead: 'Form' } }]);
assert.strictEqual(r.method, 'PATCH'); assert.strictEqual(r.ownerId, '100156856');
assert.strictEqual(r.body.properties.hubspot_owner_id, undefined);       // existing owner kept
assert.strictEqual(r.body.properties.pye_localiq_lead, 'Form;Text');
console.log('all pick checks pass');
