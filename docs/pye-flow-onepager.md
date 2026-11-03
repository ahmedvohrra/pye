# How the outbound system works, end to end

Written for Jègil, 2026-09-08. Everything below is built and running unless it
says otherwise.

---

## 1. Where the names come from

Two segments, built two different ways, because they behave in opposite ways.

**Franchise operators.** Every US franchisor files a disclosure document each
year listing its franchisees. Most people read the big list of operating stores,
which gives a company name and a store phone and is close to useless. The
valuable part is a much shorter list in the same filing: franchisees who have
signed an agreement and have not opened yet. That one carries a real person and
a direct email for almost every row.

We screened 357 restaurant brands this way. About one in four publishes enough
to work with.

**Independent restaurants.** No filing exists, so the list is built from city
business licence records joined to the restaurant's own website. City records
name the legal owner and their role. The website gives the address to write to.

This part is city by city, not national, because it depends on the city
publishing owner records. Chicago does and is the strongest source we have found.
New York does not, so New York rows carry the restaurant but not the owner's
name.

---

## 2. What tells us which email to send

Each row gets a signal, and the signal picks the sequence. No signal, no send.

| Sequence | What has to be true | Status |
|---|---|---|
| Opening a location | Signed a franchise agreement, not open yet | Running |
| We can see their POS | Their ordering vendor is visible on their own site | Running |
| Hiring counter staff | A dated job posting | Needs a job data source |
| Reviews mention service or accuracy | Google review complaints | Needs a review data source |

The last two are not switched on. We have written the copy but we have no way
yet to tell which restaurants the signal is true for, and I will not send
"you have counter roles open" to someone we have not checked.

Both are solvable for roughly thirty dollars a month with a tool already in the
budget. That is a decision waiting on you.

---

## 3. What is ready to send today

| | Rows |
|---|---|
| Opening a location | 119 |
| We can see their POS | 533 |
| **Total** | **652** |

Of the POS rows, 582 run Toast, which is the segment the cash sequence is
written for.

At 200 to 300 a week this is about three weeks of sending, which lines up with
how long the mailboxes take to warm.

---

## 4. Before anything is sent

Every address is verified for deliverability first. Nothing goes out on a
guessed address, and we never build an email from a company name, because that
reliably produces real-looking addresses belonging to a different company.

Sending runs from separate domains, not Pye's. If a domain's reputation drops it
is pulled and replaced, and nothing we do touches your main domain.

---

## 5. What happens to a reply

1. Replies come to me, not to a shared box. I answer them.
2. If they are interested and fit, I book the meeting.
3. Your rep gets the meeting with the context attached: who they are, what they
   run, what signal we hit them on, and the full thread.

Your rep does no prospecting and no chasing. They take the call.

Tell me how you want them delivered, calendar invite straight to the rep, a
shared sheet, or into your CRM.

---

## 6. What we measure

- Inbox versus spam, per sending domain, tested weekly against real inboxes.
- Reply rate.
- Meetings booked.

Not open rate. Apple loads the tracking image automatically whether or not
anyone opened the mail, so the number is inflated and does not mean anything.
The image is also itself a spam signal, so measuring opens makes it more likely
we land in spam. Click tracking we can run if you want it.

---

## 7. What is blocking us

| Blocker | Who |
|---|---|
| Domains and mailboxes bought and warming | You, about $70/month, and it takes 2 to 3 weeks |
| Pye's monthly price per location | You, needed for the ROI line |
| One review turnaround example | You |
| Territory, if you have one | You |
| Job and review data sources switched on | You, about $30/month |

The mailboxes are the real constraint on launch date. The list will be ready
before they are, so the sooner that starts the sooner we send.
