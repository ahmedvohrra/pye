// n8n Code node "Pick contact and owner" (Run Once for Each Item).
// Input: the HubSpot contact search result. Reads the parsed lead from node "Parse LocaliQ email".
// Picks the real contact for this phone (ignores Zoom Phone junk), keeps its owner,
// or gives a new/unowned lead the next SDR in turn (Wilson, Karl, Wilson, ...).
const SDRS = [
  { name: 'Wilson Malbas', id: '100156885' },
  { name: 'Karl Justine Buenaventura', id: '100156856' },
];
const lead = $('Parse LocaliQ email').item.json;
const results = ($input.item.json.results || []);
const isJunk = c => /zoom/i.test(((c.properties.firstname || '') + ' ' + (c.properties.lastname || '')))
  || /zoom/i.test(c.properties.hs_object_source_detail_1 || '');
const real = results.filter(c => !isJunk(c))
  .sort((a, b) => String(a.properties.createdate).localeCompare(String(b.properties.createdate)));
const contact = real.find(c => c.properties.hubspot_owner_id) || real[0] || null;

let ownerId = contact && contact.properties.hubspot_owner_id;
let assigned = false;
if (!ownerId) {
  const sd = $getWorkflowStaticData('global');   // persists between production runs
  const i = (sd.sdrTurn || 0) % SDRS.length;
  ownerId = SDRS[i].id;
  sd.sdrTurn = i + 1;
  assigned = true;
}

const kinds = new Set(String((contact && contact.properties.pye_localiq_lead) || '').split(';').filter(Boolean));
kinds.add(lead.kind);
const props = { pye_localiq_lead: [...kinds].join(';') };
if (assigned) props.hubspot_owner_id = ownerId;
if (!contact) {
  Object.assign(props, {
    firstname: lead.first || 'LocaliQ',
    lastname: lead.last || (lead.kind === 'Call' ? 'caller' : 'texter'),
    phone: lead.phoneE164,
    lifecyclestage: 'lead',
  });
  if (lead.email) props.email = lead.email;
}
return { json: {
  contactId: contact ? contact.id : null,
  isNew: !contact,
  ownerId,
  method: contact ? 'PATCH' : 'POST',
  url: 'https://api.hubapi.com/crm/v3/objects/contacts' + (contact ? '/' + contact.id : ''),
  body: { properties: props },
}};
