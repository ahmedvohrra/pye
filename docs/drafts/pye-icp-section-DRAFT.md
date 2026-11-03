# Who We Target and How We Find Them

---

## 1. Two segments, and they behave completely differently

We target counter-service restaurant operators. But the two halves of that list
have to be worked in opposite ways, and this is the most important thing we
learned while building the list.

|  | Who they are | Getting the name | Getting the email |
|---|---|---|---|
| **Franchise operators** | Own several locations of a national brand | **Easy.** The brand files a federal disclosure document every year that lists its franchisees by name. | **Hard.** They trade as shell companies like "JM Sylva, LLC" with no website and no company inbox. |
| **Independent restaurants** | Own their own concept | **Hard.** No filing exists for them. | **Easy.** It is a real business with a real website and a real inbox. |

Each is strong exactly where the other is weak. So we run both, with a different
method for each. Trying to run one method across both is what fails.

---

## 2. Franchise operators: the list is already public

Every US franchisor has to file a Franchise Disclosure Document each year, and
Item 20 of that document lists their franchisees. We pull these free from a
state registry, no scraping and no paid data.

**What we found:** Item 20 is not one list, it is several, and they are not
equal.

- The **big list of currently operating stores** gives a company name and a store
  phone. Almost none of it carries a contact email. This is the list most people
  stop at, and it is close to useless for outreach.
- The **short list of franchisees who have signed but have not opened yet** gives
  a real person's name and a direct email for almost every row.
- The **developer list** and the **recent transfer list** are similar: small,
  named, and contactable.

**The short list is also the best-timed lead we have.** Someone who has signed a
franchise agreement and has not opened yet has to buy a POS and a kiosk before
the doors open, and has no existing vendor to rip out. That is the "opening a
location" sequence, sourced from a federal filing instead of guessed from a job
post.

We screen brands before working them, so we only spend time on the ones whose
filing actually carries contacts. Roughly one restaurant brand in five does.

**Honest limit:** for brands that publish names but no emails, we do not
currently have a reliable way to reach the operator. See section 4.

---

## 3. Independent restaurants: build the list from city records

No filing exists for independents, so we build the list ourselves from two free
public sources and join them:

1. **City business licence records** give the legal owner's first name, last name
   and title, such as President or Managing Member. Business licensing is a city
   function, which is why this exists at all.
2. **OpenStreetMap** gives the restaurant's real website.

Joining the two gives a row with a named human, their role, and their real web
domain. We filter out national chains, hotel and airport caterers, and grocery,
so what is left is genuinely independent operators.

From there we get the email cheapest-first: read it off the restaurant's own
website, and only pay for a lookup on the ones that do not publish one.

This is built city by city rather than nationally, because it depends on the city
publishing owner records. Chicago is the strongest source and is already built.
New Orleans and two Maryland counties are wired up next.

---

## 4. What we tested and rejected

We would rather tell you what does not work than quietly let it into the list.

**Paid contact databases do not work on franchise operators.** We tested this
directly against real franchisees. Given a name and their franchise company, the
tool returned nothing at all. Given their LinkedIn profile, it returned an
address on the *franchisor's* corporate domain every time, and marked some of
them verified. Mailing those reaches the brand's head office, not the operator,
which is worse than not mailing.

We also tested it against operators whose real address we already had. It did not
match a single one.

**The same tool works well on independents.** The difference is not the vendor.
An independent owns its own web domain and a franchisee does not, and these tools
work by finding a company's domain and building an address on it.

**We never guess a company's domain from its name.** Guessing produces confident,
real-looking addresses that belong to a completely different company, and we have
seen it do exactly that. Every domain we use comes from the restaurant's own
public listing.

---

## 5. The approach we are taking

1. Pull the "signed but not yet open", developer and transfer lists from every
   restaurant brand's filing. Free, and it is the best-timed segment we have.
2. Build independent restaurant lists city by city, starting with Chicago.
3. Read emails off restaurant websites before paying for any.
4. Use paid lookup only on independents, where it actually works.
5. Never mail an address we cannot trace to a real person at a real business.

---

## 6. One decision we need from you

The brief says operators with **4 to 20 locations**, and also a revenue range
whose floor is well below what four counter-service locations would do. Those two
do not agree: that floor describes a **single** location.

This matters, because the overwhelming majority of independent restaurants have
one location. If 4 to 20 is a hard rule, the independent segment nearly
disappears and most of the volume goes with it.

**Our read:** for independents, revenue and counter-service format should be the
filter, not location count. A busy single-location restaurant is a good kiosk
customer. For franchise operators, 4 to 20 stays as is.

Confirm which way you want this, because it decides where most of the volume
comes from.
