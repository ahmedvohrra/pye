# Pye automations (HubSpot and around it)

Last checked: Dec 15, 2026 (HubSpot portal 19497497). 56 HubSpot workflows in total.

## Built by Claude

| Name | Type | Status | What it does |
|---|---|---|---|
| Meta ad leads: call task for owner | Contact workflow | ON (Dec 15) | New contacts with utm_campaign containing meta_ads get a Call task "Call new Meta ad contact", due right away, for their contact owner. Does not change owners. Re-enroll off. Only new contacts from Dec 15 on (the 66 older ones were not enrolled). |
| SDR Lead Follow-up | Dashboard | Live | 6 reports: Meta leads with no logged call, with no next task, by SDR; SDR leads by lead status; open sales deals by stage and owner; calls logged by SDR (last 7 days). |
| SDR follow-up daily (Ahmed) | Dashboard email | Daily 8 AM CST (7 PM PKT) | Sends the dashboard to Ahmed only, with a PDF of it attached. |

## Owner assignment (not a HubSpot workflow)

- Meta ad leads get an owner when the contact is created, by the site integration. It alternates Wilson and Karl.
- No HubSpot workflow changes contact owners.

## Published HubSpot workflows (ON)

### Contact email nurtures (Weeping Willow, list or manual enrollment)
- [2026-SHIFT4-JULY4] Shift4 New LP 17 Day Nurture
- [2026-JUNE-DEAL] Dealer Campaign (Upgrade)
- [2026-4N1-SpotOn] Video 4N1 Creme Flex
- [2026-4N1-Sky|S4] Video 4N1 Creme Flex
- [DL4N1-SkS4] Video 4N1 Creme Flex
- [2026-DEALER] Video Dealer Campaign Program 2026
- [2026-FOCUS]
- [2026-POSitouch]
- [2026-SHIFT4]
- [2026-SKYTAB] (cloned)
- [SKYTAB] SkyTab 17 Day
- [FREE MONTH] Free Month Warm Nurture
- [COLD-2025] Cold Prospect Nurture
- [ACTIVE-2025] Active Lead Nurture 14 Day Drip: enrolls on form submits, LocaliQ Leads segment, Recent Conversions segment. Sets marketing contact and sends emails.
- [LONG TERM-2025] LTN / Unresponsive Nurture

### Contact, other
- (WW) Meeting Notification (event trigger)

### Deal workflows
- Create and assign tasks when a new deal is created
- Quote Review: Notify and Set Status
- Slack notifications: Closed Won, Initial Payment Successful, Ready to Ship, Shipment Date Set, Active Customer
- Stamp Closed Won Date
- Move Closed Won Deal to Customer Activation Lifecycle Pipeline
- Customer Setup Complete: Move to Ready to Ship
- Customer Setup Complete: Add recurring ACH
- ACH Successful moved to Ready to Ship
- Reseller Selection Required Before Closed Won
- TEST: Deal Origin

## Off (not running), notable
- Assign new web leads (contact, last used Dec 2024)
- Paid Social UTM Fix
- [ACTIVE] Pye Active Lead Nurture 2024
- [LTN|UNR] 2024 (two versions)
- [REF] Bonus Referral
- [CONF.] Pye Canada Conf.
- [TIM] Tim One-Off Email; Newsletter One-Off Email
- [Dealer] Pye Dealer Program 2024
- [ACTIVE] Leading Hospitality and Food Service Expo
- (WW) [NRA-2025] Lead Follow Up
- [FSTEC] Post Conf and List Nurture
- Block Proposal Without Quote Approval
- Partner and Reseller Pipeline "Contract sent"
- Define an Ideal Customer Profile (company)
- Create and assign tasks when a new deal is created (second copy)
- Several "Unnamed workflow"s

## Clash check (Dec 15)
- No other ON workflow triggers on meta_ads, creates contact tasks or changes contact owners. The deal task workflow acts on deals only. No clash.

## Outside HubSpot (gaps)
- LocaliQ text and call leads arrive only as Outlook emails. They are not in HubSpot.
- Instantly replies have no "Interested" status sync into HubSpot.
- Zoom Phone creates "Auto Zoom Phone" duplicate contacts instead of logging the call on the lead.
