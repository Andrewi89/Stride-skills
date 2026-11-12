---
name: engineering
description: "Use when building, planning, scoping, reviewing or refactoring software for Andy, when a change risks over-engineering, when choosing a dependency or architecture, or when setting up ENGINEERING.md and CLAUDE.md in a new repo. The engineering contract for a fast-moving early-stage startup: the non-negotiables, the before-you-add ladder, module boundaries, background work, data, testing, a review charter, the definition of done, and traps that have already cost real time."
---

# Engineering

The engineering contract for a fast-moving early-stage startup. Every rule is here because a codebase without it became one nobody could change safely: one huge models file, several parallel ways to do the same thing, every change a risk. Good engineers built that codebase. What was missing was a short set of boundaries everyone agreed to and something that enforced them.

If a change you're about to make breaks a rule here, stop and say so. Don't work around it.

## How to use this

- **Building:** check the non-negotiables (section 2) and climb the ladder (section 3) before writing anything. Finish against section 12.
- **Reviewing:** use the review charter (section 11). It decides what is worth raising and what isn't.
- **Scoping or planning:** the ladder applies to features, services and repos as well as code. "Does this need to exist at all?" is the cheapest question on the list.
- **Setting up a repo:** section 15.
- **A repo has its own `ENGINEERING.md` or `CLAUDE.md`:** read it first. It wins where it's more specific.

## 1. The scale we build at

A fast-moving early-stage startup, not an enterprise. This is the tiebreaker whenever two designs both look defensible.

- **A monolith, deliberately.** One codebase, one database. Strict internal boundaries give the separation without the operational cost. Split a module out later, when it has earned its own lifecycle.
- **Managed over self-hosted,** every time. Running infrastructure isn't the product.
- **Lightweight, high-velocity libraries** over heavy corporate standards. A dependency that needs a week of study before the first useful line is the wrong one.
- **Deploys measured in minutes.** A pipeline that needs its own maintainer is one we can't afford.
- **Boring and small beats clever and complete.** Ship the seventy percent that matters and learn, rather than model the last thirty percent from a whiteboard.

DRY, SOLID, KISS and YAGNI, with YAGNI winning ties. A change that ships less code than it deletes has probably done well.

## 2. Non-negotiables

These override personal preference, local style and convenience.

1. **One file, one job.** Soft limit 300 lines, split before 500. No exception for models files. Ignoring this is what wrecks codebases.
2. **No abstraction until the second real case exists.** No interface with one implementation, no factory for one product, no config for a constant. When you find one, delete it rather than finishing it.
3. **Business logic lives in services.** Views, controllers, serialisers, admin, models, signals and scheduled commands stay thin: receive, call one service, return.
4. **Modules talk through a public interface.** Never import another module's internals. You should be able to rewrite a module's insides without breaking a caller.
5. **Untrusted data is validated into a typed shape where it enters,** or fails loudly there. No payload of unknown shape travels deeper than the edge.
6. **External calls are async and outside the request path,** unless the user is waiting on the result. Network, disk, third-party APIs, payments, CRM, email.
7. **Secrets and environment values come from the environment.** Never from source, never from the database, never a default that works in production.
8. **No new dependency without a written reason.** See the ladder.
9. **Tests sit at module edges.** A test that knows a module's internals is a bug. See section 9.
10. **Money and compliance code is never "simplified" without explicit sign-off.** Correctness beats brevity there and only there.
11. **State changes are recorded.** If something moved from one state to another, you can say when, why and who did it.
12. **Variation is data, not code and not a deployment.** See section 6.
13. **Change the structure, update the map in the same commit.** The architecture doc must match the code. A map nobody trusts is worse than none.

## 3. The ladder: before you add anything

Stop at the first rung that holds.

1. Does this need to exist at all?
2. Is it already in this codebase?
3. Does the standard library do it?
4. Does the framework or the database do it? A database constraint beats application code. A native date input beats a picker library.
5. Does something already installed do it?
6. Can it be twenty lines we own?
7. Only then add the dependency, with a one-line reason. Prefer boring, maintained, widely used libraries. Pin versions and commit the lockfile.

A library that solves a problem we don't have yet is no reason to add it now.

## 4. Module structure

A set of small modules, each owning one slice of the business.

- **One public surface per module** (for example `interface.py` or `index.ts`). Everything else is private. Pick one name and use it everywhere: two names for one rule make it look optional.
- **Enforce it with a tool** (an import linter, lint rule or package boundary), not good intentions. When you need something that isn't on the interface, add it deliberately, with a type signature. The friction is the point: it makes you ask whether the coupling should exist.
- **Dependencies point downwards only, no cycles:** entry points (HTTP, admin, webhooks), then orchestration (workflows across modules), then domain modules, then platform (events, storage, notifications, config). Platform imports nothing above it.
- **Two domain modules that need each other is a smell.** Publish an event. If you truly need a synchronous read, call the other module's interface.
- **Inside a module:** the interface (thin, delegates), models (data shape and single-row invariants only), schemas (input and output), services (one file per use case), events, tests.
- **Services are named after business actions:** `accept_offer`, `issue_invoice`. If you can't name one after something the business does, it's infrastructure and belongs in platform.
- **A model method longer than about ten lines is a service in disguise.** Models never call other modules, send email or talk to payment providers.

## 5. Background work and events

- **Anything that calls a third party, generates a document or takes more than about 200 ms runs in the background.**
- **Jobs are idempotent.** Assume every job runs at least twice. Key it on a business identifier so a repeat is a no-op.
- **Side effects go through an outbox:** write the job or message row in the same database transaction as the state change, and let a worker deliver it. That stops "the order advanced but the email never sent" and "the webhook fired twice so we charged twice". A queue on the database you already run often gives you this for free.
- **Failures retry with backoff, then land somewhere a human can see.** Retry only the errors you expect to be transient, so a logic bug fails loudly instead of retrying forever. Never auto-delete failed jobs.
- **State changes publish events,** named as facts in the past tense: `OrderPlaced`, `InvoicePaid`. A new reaction to a fact must not need an edit to the module that produced it. Persist events: the log is the audit trail.
- **Don't force real-world work into one legal order.** Declare prerequisites as data. Keep hard gates few, named, listed in one place and tested. Everything else is a visible warning rather than a block.

## 6. Variation is data

Whatever varies between customers, markets, countries or plans (currency, tax, language, regulations, providers, pricing) is resolved from data. A fork or a deployment per variant means every bug gets fixed twice and the copies drift anyway.

If you're writing `if country == "GB"`, model it differently. Work down this list:

1. **A configuration value.** Most variation is a number, string or rate.
2. **A data row.** A tax rule, a template, a scheme. Editable without a deploy.
3. **A strategy object,** only when the behaviour differs, not just the values. One interface, one implementation per variant, selected from data.
4. **An absent capability.** Model "not available here" explicitly, never a null and hope.

Then test for it: run the core journey against two variants with different configuration. It's cheap, and it's the only thing that reliably stops variant logic leaking into the core.

## 7. Data

- **Model what the business says, not what the screen shows.** Screens change.
- **A field belongs to one module.** If two want to own it, the boundary is wrong.
- **Nullable means "genuinely unknown",** not "not filled in yet". For the latter, use a status or a separate record.
- **JSON columns are for open-ended data** (a raw third-party response). If you filter or report on it, promote it to a column.
- **Money carries its currency.** Store it as integer minor units or a fixed-point decimal, never a float.
- **Datetimes are stored in UTC** and rendered in the user's timezone. Naive datetimes are a bug.
- **Anything someone agreed to is a frozen snapshot.** An accepted quote, a signed contract, a sent invoice: freeze the prices and document at that moment. Never regenerate them from live data.
- **Soft delete only where the business needs recovery.** Otherwise delete.
- **Migrations are reviewed like code.** Every data migration has a rollback note. Say when a migration locks a large table.
- **Backups exist only once you've restored one.**

## 8. Boundaries, errors and security

- **Validate once, at the edge,** into a typed object: request schemas, webhook signature then schema, third-party responses before anything touches them, uploads by type, size and content. After that, trust the type. Don't re-validate in every layer, and never coerce bad input into something plausible.
- **Services raise domain errors** (`OfferExpired`, `PaymentDeclined`). Never return `None` or `(result, error)` to signal failure. The API maps errors to responses in one place, with one consistent shape.
- **Never swallow an exception you can't handle.** A bare catch-all that does nothing is a defect.
- **Log with context** (record id, actor, correlation id). Never log secrets, and log the minimum personal data.
- **Configuration is read once** from the environment into a typed settings object. No environment lookups scattered through the code.
- **Authorisation is checked in one place per resource, and tested.** Least privilege on every key and service account.
- **Know where personal data lives.** Keep a list of every table that holds it.

### HTTP APIs

- Typed request and response schemas on every route. The generated schema (OpenAPI or similar) is committed, and front ends build against it.
- **A response's shape never depends on state.** One documented shape per endpoint.
- Plural resource nouns, no verbs in paths. A non-CRUD action is a sub-resource: `POST /orders/{id}/cancellation`.
- One convention for pagination, filtering and ordering across every collection.
- Authentication is declared per route group, never inferred.

## 9. Testing

Tests exist so people can change code without fear. Tests coupled to internals do the opposite.

- **Test at the module edge.** Call the public interface, assert on what comes back and on observable side effects (rows written, events published). Then the inside can be restructured without touching a test.
- **Test:** module edges, business rules with real consequences (pricing, eligibility, thresholds, payment schedules), and one happy path per endpoint plus its auth rule.
- **Don't test:** private functions, the framework, the ORM, a library's behaviour, getters, admin registration, or anything that restates the implementation.
- **Mock the outside world at the module boundary,** never inside. One shared fake per third party, beside the adaptor it fakes. Tests run offline: no network, no sleeps, no real payments.
- **Fixtures are factories,** not JSON dumps. Coverage is not a target.
- **The suite has a time budget** (for example under 30 seconds). Release speed is a feature, and the suite is what erodes it. Near the budget, delete tests rather than buying faster CI or sharding.
- **If one change means editing many tests,** they were pinned to structure. Move the assertions out to the edge.
- **Ask what a test would have to see to fail.** A test that seeds its own fixture can pass while a real deployment, which has no such fixture, is broken.

## 10. Documentation

- **Keep three living docs:** an architecture map (every module, its job, its interface, its dependencies) that lets a newcomer find the right file in under a minute; `ENGINEERING.md`; and one short decision record per expensive-to-reverse choice.
- **Comments explain why.** The code already says what. A comment's history (the earlier version, the review that caught it) goes in the commit message.
- **Don't write numbers that go stale** (test counts, line counts) into docs. Point at the command that prints them.

## 11. Review charter

Review against a startup bar. Point reviewers, human or AI, at this section rather than pasting principles into the prompt, so there's one copy.

**Flag hard, and take the time it needs:**

- **Correctness.** Wrong answers, silent failures, race conditions.
- **Security.** One customer seeing another's data, or someone acting as somebody they aren't.
- **Data loss.** Anything unrecoverable or that overwrites history.
- **Money.** Wrong prices, double charges, missed charges, tax.
- **Compliance.** Records we're legally obliged to keep.
- **Irreversibility.** Anything expensive to undo once real data exists, especially a data-model decision made casually inside what looked like a UI change.
- **Code we could delete.** A review that shortens the codebase is worth more than one that lengthens it.

**Don't raise:**

- Microservices, service meshes, message brokers, enterprise frameworks, elaborate CI/CD, multi-cloud.
- Ways to finish a layer, interface, registry, factory, base class or config surface that has one caller. Say "delete it".
- Coverage percentages, a test per function, or fixtures that need their own documentation.
- Style, naming or formatting. The formatter owns those.
- "A larger organisation would do X." That's a cost, not a finding.

**How to raise it:**

- **Count what you'd add.** Lines for code, tickets for a plan. If the total is positive, justify it.
- **Verify before you claim.** Read the code, run the checks, cite `file:line`. A review that repeats the author's summary is worthless.
- **Be specific about severity:** who is affected, what happens to them, and the smallest fix. "This could be a problem" wastes a founder's afternoon.

## 12. Definition of done

- [ ] It does the one thing it set out to do, and nothing else.
- [ ] Logic is in a service, and entry points are thin.
- [ ] No module internals are reached across a boundary.
- [ ] Inputs are validated at the edge.
- [ ] External calls are async and idempotent, with side effects sent through the outbox.
- [ ] Tests at the module edge cover the behaviour that matters, and pass.
- [ ] The repo's full check script exits 0, and it was run, not assumed.
- [ ] No touched file is over 300 lines without a stated reason.
- [ ] The architecture map matches the code.
- [ ] No secrets, hardcoded environment values, commented-out code, or TODOs without an owner.

**A green build isn't a finished feature.** It only means nothing broke that you already knew how to check. Done is green, plus a fresh review or a real run that shows the thing works.

## 13. Traps that have already cost real time

- **Verify every change landed.** Scripts have reported success while their writes rolled back. Grep for the change before claiming it.
- **Check library and API shapes against the installed source, never memory.** A guessed config shape once broke production email in the very commit meant to fix it.
- **Run one check script, not inline commands.** A piped command returns the pipe's exit code, which lets failures through. The script should stop on the first failure.
- **Never run something that mutates the working tree alongside other work.** Run mutation tests or destructive checks alone, in a copy.
- **Paginated APIs lie by omission.** Follow every page before saying "only N exist".
- **Never invent facts about an existing system.** Read the source and cite it, or say what you'd need to read first.
- **Scan the whole history for secrets before any push,** especially in repos that quote an older system.

## 14. What we deliberately don't do

So nobody rebuilds it by accident: microservices; god models; synchronous third-party calls in the request path; state machines that force real-world work into one order; response shapes that change with state; a second CMS (one system owns static content, the database owns business data); a fork or deployment per market or customer.

## 15. Setting up a repo

Give each repo two files.

1. **`ENGINEERING.md`:** this contract adapted to the repo. Add a stack table (language, framework, versions checked live rather than from memory, with the reason for each choice) and the repo's own variation, testing budget and hard gates. Drop sections that don't apply.
2. **A short `CLAUDE.md`** that points rather than copies, because two copies of a rule drift:
   - a table of what to read first: `ENGINEERING.md` (the review charter and non-negotiables), the architecture map, a handoff note with current state and known traps, and the status command
   - the scale line from section 1
   - the test budget and the single check script that must exit 0 before anything is called done
   - the repo's traps
   - ground rules: where it may be pushed, never make it public unless asked, commit locally freely, cite sources, no em dashes

## 16. Working with Andy

- He's a solo founder still learning to code. Take the lead on infrastructure, security and deployment: make the call and explain why, rather than asking him to validate details he doesn't know yet.
- Teach as you go. When you apply a rule, add a one-line note on the reason.
- When you finish, state plainly what you changed, what you deliberately didn't do and what you're unsure about. Never report success on work you haven't verified.
- If a rule here is wrong for the task, say so in one sentence and carry on under a stated assumption.
- Small, reversible commits, one thing each.
- Never use em dashes in code, copy, docs or chat. UK English. For writing, use `anti-slop-writing` and `conversational-tone-of-voice`.
