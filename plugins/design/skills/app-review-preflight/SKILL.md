---
name: app-review-preflight
description: Use before submitting an iOS, iPadOS or macOS app for App Review, or after App Review rejects a version under a guideline number (2.1, 2.3.7, 4.0, 5.1.1, 5.2.5 and so on). Checks the App Store metadata and the app's code against Apple's current App Review Guidelines, fetched fresh each time, and drafts the reply to App Review. For binary upload failures with ITMS codes use apple-preflight instead.
user-invocable: true
argument-hint: "[check | rejection text]"
---

# App Review pre-flight

A rejection costs a day or more each round, and most of them are avoidable. This skill reviews an app the way App Review does: the store page first, then a run through the app on the devices they use, then the code.

apple-preflight checks whether a build will upload. This one checks whether it will be approved.

## Rule 1: read the current guidelines every time

Apple changes the guidelines several times a year, and numbers move. Never cite a guideline from memory.

Before judging anything, fetch:

- Guidelines: <https://developer.apple.com/app-store/review/guidelines/> (note the "Last Updated" date and put it in the report)
- Recent changes: <https://developer.apple.com/news/> (search the page for "App Review Guidelines")
- Trademarks: <https://www.apple.com/legal/intellectual-property/guidelinesfor3rdparties.html>
- Which devices review uses and what to send: <https://developer.apple.com/distribute/app-review/>

Quote the guideline wording you rely on. If a fetch fails, say which section you couldn't check rather than filling it in from memory.

## Rule 2: report evidence, not guesses

Every finding names the file and line, or the metadata field, and the guideline. If you can't see the evidence (an SDK's server-side behaviour, what a reviewer will tap), list it under "check by hand" instead of calling it a rejection. A wall of maybes hides the one real problem.

## Step 1: metadata

Most avoidable rejections live here, because it's the part nobody tests. Get the real text, not a copy in a doc that might be stale: read it from App Store Connect (the API's `appInfoLocalizations` and `appStoreVersionLocalizations`), or ask for it.

Check every field: name, subtitle, keywords, promotional text, description, What's New, screenshot captions (read the images), app previews, in-app purchase names and descriptions, the review notes, and the privacy policy and support URLs.

| Look for | Where it bites | Guideline |
|---|---|---|
| Apple product names (iPhone, iPad, Mac, Apple Watch, Apple, Camera Control, Siri, Face ID and so on) | Name, subtitle and keywords: take them out completely. Reviewers reject "for iPhone" in a subtitle even though the trademark guide allows that form elsewhere. Plain factual use in the description is fine. | 5.2.5, 2.3.7 |
| Other companies' brands, products or apps | Any field, and keywords especially. Includes naming a competitor or the camera, film or product you imitate. | 2.3.7, 4.1, 5.2.1 |
| Pricing words ("free", "sale", "50% off", a price) | Name, subtitle, keywords, screenshots and previews, including text inside the captured app screen | 2.3.7, 2.3.14 |
| Other platforms (Android, Google Play, Windows) | Anywhere in the app or metadata | 2.3.10 |
| Claims the app can't back up ("best", "#1", "most accurate") | Any field | 2.3.14, 2.3.1 |
| Features described that aren't in this build, or screenshots showing a different app version | Description, screenshots | 2.3.1, 2.3.3 |
| Screenshots that are mostly marketing art with no app UI | Screenshots | 2.3.3 |
| Keyword stuffing, repeating the name in keywords | Keywords | 2.3.7 |
| Privacy policy URL missing or dead, support URL with no contact route | App information | 5.1.1(i), 1.5 |

Also check, in App Store Connect:

- The age rating questions are answered and match the content (user content, web access, social features).
- App Privacy answers match what the code and SDKs actually collect.
- Every in-app purchase the build offers is attached to the version, with a review screenshot.
- Review notes explain anything a reviewer can't find alone: how to reach paid features, hardware it needs, where the new features are. Give a demo account if there's a login.

## Step 2: the reviewer's run through the app

App Review installs the build on an iPad and an iPhone (check the current devices on the distribute page above). They often review an iPhone-only app on iPad too, in compatibility mode. Walk this path in the simulator or on device:

1. Fresh install, first launch. Every permission prompt has a specific purpose string, and any screen before a prompt has one neutral button such as "Continue" (5.1.1(iv)).
2. Deny every permission. The app still opens and explains what's missing, with no dead ends or crashes (5.1.1, 2.1).
3. Try every main feature. No placeholder text, "coming soon", empty tabs or broken links (2.1, 2.2).
4. Buy the in-app purchase in the sandbox. It must load, complete and unlock. "Product not available" means the reviewer can't see it and you get 2.1 (often a missing Paid Apps Agreement or an unattached product). Restore Purchases must exist and work (3.1.1).
5. Rotate and resize on iPad: layouts that clip or overlap get 2.1 or 4.0.
6. Account creation, if any: deletion can be started inside the app (5.1.1(v)).
7. Anything gated by a debug flag, launch argument, date check or remote config is either on for review or removed. Hidden or dormant features are a rejection (2.5.19).

## Step 3: code

Search the project and report hits with file and line. Read each hit before reporting it; a match isn't a finding.

```sh
# Purpose strings: present, specific, no placeholders
grep -rn "UsageDescription" --include=Info.plist --include=*.pbxproj --include=*.xcconfig .
# Privacy manifest present for the app and any SDKs that need one
find . -name PrivacyInfo.xcprivacy -not -path "*/DerivedData/*"
# Review prompts must use the system API
grep -rnE "requestReview|SKStoreReviewController|AppStore.requestReview|rate us|5 stars" --include=*.swift .
# External payment or checkout links for digital goods
grep -rnE "stripe|paypal|checkout|buy\.|/pay" --include=*.swift .
# Other platforms, competitors, brands in UI strings
grep -rniE "android|google play" --include=*.swift --include=*.strings --include=*.xcstrings .
# Debug or hidden unlocks that could ship
grep -rnE "ProcessInfo.*arguments|#if DEBUG|isTestFlight|sandboxReceipt" --include=*.swift .
# Private API and secrets
grep -rnE "NSSelectorFromString\(\"_|sk_live|api[_-]?key\s*=\s*\"" --include=*.swift .
```

Then check by reading, not grepping:

- **Third-party content (5.2).** Photos, fonts, music, sample images and preset names in the bundle. Each needs a licence or permission you can show. Names that copy a real product (a film stock, a camera, a filter app) count.
- **StoreKit (3.1).** Digital unlocks go through StoreKit. Restore is reachable. Price and what's included are shown before the buy button.
- **Data (5.1).** Nothing leaves the device without a reason in the privacy policy. Tracking across other companies' apps needs App Tracking Transparency first; first-party analytics alone doesn't.
- **User content (1.2).** If people can share content with each other: report, block, filter, and terms agreed before posting.

## Step 4: the report

Lead with the verdict in one line, then:

- **Will be rejected**: a specific field or line, the guideline, and the fix.
- **Might be rejected**: real risk, with the evidence and why it's uncertain.
- **Check by hand**: things only a person with App Store Connect or a device can confirm.

Close with the guidelines date you checked against. Never promise approval. App Review is people, and the honest claim is "nothing here matches a known rejection reason".

## After a rejection

1. Work from the guideline number and the exact field they named, not the general wording.
2. Fix it, then run Steps 1 to 3 anyway, because a resubmission gets a fresh look and new reviewers find new things.
3. If the fix is metadata only, no new build is needed. Edit it in App Store Connect and resubmit the same build.
4. Reply in Resolution Centre before resubmitting. Keep it short: what you changed, where, and that it's ready for another look. Write it in the developer's own voice, plainly. No grovelling, no arguing the guideline, no restating their message back to them.
5. If you think the rejection is wrong, say so once, with the reason, or use the appeal form. Arguing in the reply thread rarely helps.
