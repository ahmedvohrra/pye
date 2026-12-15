"""Writes localiq-to-hubspot.n8n.json from parse.js and pick_owner.js. Run: python3 build_workflow.py"""
import json, pathlib, uuid
here = pathlib.Path(__file__).parent
parse_js = (here / 'parse.js').read_text()
pick_js = (here / 'pick_owner.js').read_text()
HS = 'https://api.hubapi.com/crm/v3/objects'
CRED = {'hubspotAppToken': {'id': 'SET_ME', 'name': 'HubSpot app token (same one "Pye - LP trial form" uses)'}}

def http(name, method, url, body, pos):
    return {'name': name, 'type': 'n8n-nodes-base.httpRequest', 'typeVersion': 4.2, 'position': pos,
            'id': str(uuid.uuid4()), 'credentials': CRED,
            'parameters': {'method': method, 'url': url, 'authentication': 'predefinedCredentialType',
                           'nodeCredentialType': 'hubspotAppToken', 'sendBody': True,
                           'specifyBody': 'json', 'jsonBody': body, 'options': {}}}

def code(name, js, pos):
    return {'name': name, 'type': 'n8n-nodes-base.code', 'typeVersion': 2, 'position': pos,
            'id': str(uuid.uuid4()), 'parameters': {'mode': 'runOnceForEachItem', 'jsCode': js}}

def iff(name, left, op, right, pos):
    return {'name': name, 'type': 'n8n-nodes-base.if', 'typeVersion': 2, 'position': pos, 'id': str(uuid.uuid4()),
            'parameters': {'conditions': {'options': {'caseSensitive': True, 'typeValidation': 'loose'},
                'combinator': 'and', 'conditions': [{'id': str(uuid.uuid4()), 'leftValue': left,
                'rightValue': right, 'operator': op}]}, 'options': {}}}

find_body = """={{ JSON.stringify({
  filterGroups: [
    {filters: [{propertyName: 'hs_searchable_calculated_phone_number', operator: 'EQ', value: $json.phone10}]},
    {filters: [{propertyName: 'hs_searchable_calculated_mobile_number', operator: 'EQ', value: $json.phone10}]}
  ].concat($json.email ? [{filters: [{propertyName: 'email', operator: 'EQ', value: $json.email}]}] : []),
  properties: ['firstname','lastname','hubspot_owner_id','createdate','pye_localiq_lead','hs_object_source_detail_1'],
  limit: 20
}) }}"""
note_body = """={{ JSON.stringify({
  properties: {
    hs_timestamp: $('Parse LocaliQ email').item.json.receivedAt,
    hubspot_owner_id: $('Pick contact and owner').item.json.ownerId,
    hs_note_body: 'LocaliQ ' + $('Parse LocaliQ email').item.json.kind.toLowerCase() + ' from ' +
      $('Parse LocaliQ email').item.json.phoneE164 + ' (' + $('Parse LocaliQ email').item.json.when + ')' +
      ($('Parse LocaliQ email').item.json.duration ? '. Call length: ' + $('Parse LocaliQ email').item.json.duration : '') +
      ($('Parse LocaliQ email').item.json.message ? '<br>Message: ' + $('Parse LocaliQ email').item.json.message.replace(/</g,'&lt;') : '')
  },
  associations: [{to: {id: $json.id}, types: [{associationCategory: 'HUBSPOT_DEFINED', associationTypeId: 202}]}]
}) }}"""
open_body = """={{ JSON.stringify({
  filterGroups: [{filters: [
    {propertyName: 'associations.contact', operator: 'EQ', value: $('Save contact').item.json.id},
    {propertyName: 'hs_task_status', operator: 'NEQ', value: 'COMPLETED'}
  ]}],
  properties: ['hs_task_subject'], limit: 1
}) }}"""
task_body = """={{ JSON.stringify({
  properties: {
    hs_timestamp: new Date().toISOString(),
    hubspot_owner_id: $('Pick contact and owner').item.json.ownerId,
    hs_task_type: 'CALL', hs_task_priority: 'HIGH', hs_task_status: 'NOT_STARTED',
    hs_task_subject: 'Call back ' + ($('Parse LocaliQ email').item.json.name || $('Parse LocaliQ email').item.json.phoneE164) +
      ' (LocaliQ ' + $('Parse LocaliQ email').item.json.kind.toLowerCase() + ')',
    hs_task_body: $('Parse LocaliQ email').item.json.message || ''
  },
  associations: [{to: {id: $('Save contact').item.json.id}, types: [{associationCategory: 'HUBSPOT_DEFINED', associationTypeId: 204}]}]
}) }}"""

trigger = {'name': 'LocaliQ email', 'type': 'n8n-nodes-base.microsoftOutlookTrigger', 'typeVersion': 1,
           'position': [0, 0], 'id': str(uuid.uuid4()),
           'credentials': {'microsoftOutlookOAuth2Api': {'id': 'SET_ME', 'name': 'Outlook (ahmed.vohra@mypyepos.com)'}},
           'parameters': {'pollTimes': {'item': [{'mode': 'everyX', 'value': 5, 'unit': 'minutes'}]},
                          'event': 'messageReceived', 'output': 'raw',
                          'filters': {'sender': 'software@localiq.com'}, 'options': {}}}
nodes = [
    trigger,
    code('Parse LocaliQ email', parse_js, [220, 0]),
    iff('Is a lead?', '={{ $json.skip }}', {'type': 'boolean', 'operation': 'false', 'singleValue': True}, '', [440, 0]),
    http('Find contact by phone', 'POST', HS + '/contacts/search', find_body, [660, 0]),
    code('Pick contact and owner', pick_js, [880, 0]),
    http('Save contact', '={{ $json.method }}', '={{ $json.url }}', '={{ JSON.stringify($json.body) }}', [1100, 0]),
    http('Add note', 'POST', HS + '/notes', note_body, [1320, 0]),
    http('Open task?', 'POST', HS + '/tasks/search', open_body, [1540, 0]),
    iff('No open task?', '={{ $json.total }}', {'type': 'number', 'operation': 'equals'}, 0, [1760, 0]),
    http('Create call task', 'POST', HS + '/tasks', task_body, [1980, 0]),
]
order = [n['name'] for n in nodes]
conn = {}
for a, b in zip(order, order[1:]):
    conn[a] = {'main': [[{'node': b, 'type': 'main', 'index': 0}]]}
wf = {'name': 'Pye - LocaliQ texts and calls to HubSpot', 'nodes': nodes, 'connections': conn,
      'settings': {'executionOrder': 'v1', 'timezone': 'America/Chicago'}}
(here / 'localiq-to-hubspot.n8n.json').write_text(json.dumps(wf, indent=2))
print('wrote', len(nodes), 'nodes')
