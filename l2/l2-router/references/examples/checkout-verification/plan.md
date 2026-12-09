---
title: Checkout verification (example)
contract: 2
type: l2-adapter-pre-determined-plan-write
eyebrow: worked example · l2-router references · excerpt of checkout-verification-fe
h1: Every CheckoutModal host shows the plan step first; the verification gate moves to plan → payment.
summary: An excerpt of a real plan written on the contract 2 components. One flow carries the change by state, its notes follow the node's state, the Files fold is one `filetree`, and the test matrix is a table with diff cells.
chips: example | flow by state | filetree | diff cells
tabs: plan, testing
---
# Plan

## CheckoutModal: where the modal opens {#p-flow-modal .open}
The gate moves from `open()` to the plan → payment hand-off, so every host shows the plan before any panel.

One figure: today's flow with the change marked on it. Blue = new, dashed blue = changed. Each note below follows its node's state: `canAsk` is changed (a before/after pair), `isPlan` is new (pseudo-code), `submit` is unchanged (today's code, unmarked).

```flow
{
 "id": "cm",
 "title": "CheckoutModal verification gate",
 "caption": "CheckoutModal: the gate sits between the plan step and the payment step, for every host. Plan Continue and a direct-to-payment open both pass it; the 428 on submit still lands on verify. Blue = new or changed.",
 "nodes": [
  {
   "id": "open",
   "shape": "start",
   "name": "open(step, plan, …)",
   "sub": "opener, user logged in"
  },
  {
   "id": "isPlan",
   "shape": "decision",
   "name": "step = plan?",
   "sub": "as the opener asked",
   "state": "new"
  },
  {
   "id": "plan",
   "shape": "action",
   "name": "plan step",
   "sub": ["opens at once, no gate", "every host"],
   "state": "changed"
  },
  {
   "id": "canAsk",
   "shape": "decision",
   "name": "Ask status?",
   "sub": "!authLoading only",
   "state": "changed"
  },
  {
   "id": "ask",
   "shape": "call",
   "name": "verification answer",
   "sub": [
    "cached from page load",
    "asks if none; ≤ 800ms, fails open"
   ],
   "state": "changed"
  },
  {
   "id": "blocked",
   "shape": "decision",
   "name": "Blocked?",
   "state": "changed"
  },
  {
   "id": "verify",
   "shape": "action",
   "name": "verify step",
   "sub": "panel, flow upgrade | checkout",
   "state": "changed"
  },
  {
   "id": "pay",
   "shape": "action",
   "name": "payment step",
   "sub": "plan chosen"
  },
  {
   "id": "submit",
   "shape": "decision",
   "name": "isUpgrade?",
   "sub": [
    "handleSubmit, at click",
    "= hasPaidPlan"
   ]
  },
  {
   "id": "upg",
   "shape": "call",
   "name": "postSubscriptionUpgrade",
   "sub": "/subscription/upgrade"
  },
  {
   "id": "v2",
   "shape": "call",
   "name": "postCheckoutV2",
   "sub": "/v2/…/subscription/checkout"
  },
  {
   "id": "u428",
   "shape": "decision",
   "name": "428?",
   "sub": "upgrade or v2",
   "state": "changed"
  },
  {
   "id": "done",
   "shape": "stop",
   "outcome": "ok",
   "name": "confirmation step"
  }
 ],
 "edges": [
  {"from": "open", "to": "isPlan"},
  {"from": "isPlan", "to": "plan", "label": "yes", "state": "new"},
  {"from": "isPlan", "to": "canAsk", "label": "no (payment)", "state": "new"},
  {"from": "plan", "to": "canAsk", "label": "Continue", "state": "new"},
  {"from": "canAsk", "to": "ask", "label": "yes"},
  {"from": "canAsk", "to": "pay", "label": "no"},
  {"from": "ask", "to": "blocked"},
  {"from": "blocked", "to": "pay", "label": "no"},
  {"from": "blocked", "to": "verify", "label": "yes"},
  {"from": "verify", "to": "pay", "label": "onVerified"},
  {"from": "pay", "to": "submit"},
  {"from": "submit", "to": "v2", "label": "no"},
  {"from": "submit", "to": "upg", "label": "yes"},
  {"from": "upg", "to": "u428"},
  {"from": "v2", "to": "u428", "state": "new"},
  {"from": "u428", "to": "done", "label": "no"},
  {"from": "u428", "to": "verify", "label": "yes", "back": true}
 ]
}
```

### isPlan
New. `open()` still starts the status ask, so the answer is cached by the time the user presses Continue, but it no longer waits on it for a plan-step open: the plan step shows at once. Only a direct-to-payment open (a plan already chosen) waits for the answer here.

It reads the opener's `step` and the cached answer; it writes the modal's initial step. Plan opens take the `yes` exit; payment opens take `no` and are gated on the spot.

```pseudo-ts context/checkoutModal.tsx
if (canAsk && peekVerification(endpoint) === undefined) prefetchVerification(endpoint)   // cache it for Continue
if (step === 'plan') return show(false)                                                 // ← yes: plan step first, no gate
whenVerificationAnswered(endpoint, OPEN_WAIT_CAP_MS, (blocked) => show(blocked === true)) // no: gate on open
```

### canAsk
Decides whether anyone asks dw-auth at all. Today only paid members are asked, so new buyers never see the panel. Proposed: ask for every purchase once auth has loaded, paid or not, lifetime included. The FE gate covers lifetime too; only the BE guard stays v2-only (D1). The same condition feeds `CheckoutModal.tsx:160`'s page-load prefetch, so by Continue the answer is normally cached.

```ts context/checkoutModal.tsx:150 before
  canAskVerificationRef.current = !authLoading && dwSubscriber.hasPaidPlan;
```
```ts context/checkoutModal.tsx:150 after
  // Every purchase asks, upgrade or new, lifetime included; the BE guard covers v2 only for now (D1).
  canAskVerificationRef.current = !authLoading;
```
```ts components/checkout-modal/CheckoutModal.tsx:160 before
  useVerificationPrefetch({ enabled: !authLoading && dwSubscriber.hasPaidPlan, pathname: appPathname });
```
```ts components/checkout-modal/CheckoutModal.tsx:160 after
  useVerificationPrefetch({
    enabled: !authLoading,
    pathname: appPathname,
  });
```

| Caller | plan | Asks today | Asks proposed | Gate runs at |
|---|---|---|---|---|
| paid member, `open('plan')` (nav Upgrade, movie / episode) | undefined | yes | yes | Continue |
| paid member, `open('payment', plan)` | monthly / annual / lifetime | yes | yes | open |
| free user, `open('plan')` (nav Sign Up, movie / episode) | undefined | no | yes | Continue |
| free user, `open('payment', plan)` | monthly / lifetime | no | yes | open |

### submit
The Pay button on the payment step (or express pay on the plan step) calls `handleSubmit`. It picks the API by who is paying, not by step: lifetime for a free user, upgrade for anyone with a paid plan, otherwise a new subscription (saved card or new card, both `postCheckoutV2`). The chart keeps only the upgrade / v2 split. Lifetime is gated like every purchase (D2, D11), but `/lifetime/create` has no BE guard, so it can't 428.

```ts components/checkout-modal/hooks/usePaymentCheckout.ts:176
  const isUpgrade = !authLoading && !!dwSubscriber?.hasPaidPlan;
  const isNewLifetimePurchase = checkoutPlanCode === 'lifetime' && !isUpgrade;
```
```ts components/checkout-modal/hooks/usePaymentCheckout.ts:806
    beginCharge();
    if (isNewLifetimePurchase) return submitLifetimePurchase();
    if (isUpgrade) return submitUpgrade();
    if (expressCheckoutMode) {
      await submitSubscription(
        { billingInfoId: selectedBillingInfoId as string },
        { couponForCheckout, expressCheckout: true, paymentMethod: paymentMethodForAnalytics(selectedBillingInfo) },
      );
      return;
    }
    await submitNewCardSubscription(couponForCheckout);
```

## Files {#p-files .open}
Every path the frontend change touches; pick a file for why it changes.

```filetree apps/web
M app/subscribe/[plan_code]/page.tsx — A logged-in free user is asked for status on load; while blocked, EmailVerificationModal sits over the form. Not now goes home.
  Decisions: D3, D4
M components/account/subscription/UpgradeConfirmationModal.tsx — The account plan change passes its flow, so it keeps the upgrade copy.
  Decisions: D6
M components/checkout-modal/api/checkoutRequests.ts — postCheckoutV2 reads a 428 as "verify first", the same way postSubscriptionUpgrade already does.
  Decisions: D1
M components/checkout-modal/hooks/usePaymentCheckout.ts — A 428 from new-subscription checkout unlocks the form and opens the verify step instead of showing an error.
  Decisions: D1
M components/checkout-modal/CheckoutModal.tsx — Every buyer is asked, not just paid members. The panel gets checkout copy for new buyers.
  Decisions: D2, D6
M components/email-verification/hooks/useEmailVerificationPanel.ts — Flow comes in as a prop instead of a constant, and the return link keeps the page's query string (e.g. ?discount).
  Decisions: D5, D6
M components/email-verification/hooks/useVerifyEmailLanding.ts — The landing page's Continue button gets a checkout label; the hook returns flow for the lede.
  Decisions: D6
M components/email-verification/emailVerificationEvents.ts — /subscribe gets its own analytics campaign id; CheckoutModal keeps Native Checkout.
  Decisions: D6
A components/email-verification/EmailVerificationModal.tsx — New shared shell: Modal + panel, lifted from SuccessPageVerificationModal. Used by /subscribe and the success-page offers.
  Decisions: D7
M components/email-verification/EmailVerificationPanel.tsx — Two sentences read their verb by flow. No layout change.
  Decisions: D6
M components/email-verification/emailVerificationReturn.ts — New flow value and a new resume host for /subscribe (returns to the page only).
  Decisions: D5, D6
M components/email-verification/verificationPrefetch.ts — New markBlocked, the inverse of markVerified: sets the page's shared answer back to blocked so /subscribe's modal reopens after a 428.
  Decisions: D1
M components/email-verification/VerifyEmailLanding.tsx — The "Email verified" lede reads by flow; no stash (other browser) keeps the upgrade wording.
  Decisions: D6
M components/subscribe/checkout/useSubscriptionCheckoutSelectorState.ts — On /subscribe, a v2 428 reopens the modal over the form; the typed card stays. v1 (saved card) can't 428.
  Decisions: D1
M components/subscribe/success/components/pendragon/upgradeModal.tsx — Switches to the shared modal and names its flow; behaviour unchanged.
  Decisions: D7
M components/subscribe/success/components/readers/readersUpgradeModal.tsx — Switches to the shared modal and names its flow; behaviour unchanged.
  Decisions: D7
M components/subscribe/success/components/successPageUpgradeModal.tsx — Switches to the shared modal and names its flow; behaviour unchanged.
  Decisions: D7
D components/subscribe/success/components/SuccessPageVerificationModal.tsx — Removed: its shell is EmailVerificationModal now, and its three callers import that.
  Decisions: D7
M context/checkoutModal.tsx — open() asks for status on every purchase once auth has loaded, new buyers and upgrades alike.
  Decisions: D2
```

# Testing

## Host cases {#t-matrix .open}
Every host runs these. `+ new` cells are cases this change adds; ✓ exists today, – is skipped.

| Case | A | B | C1 | C2 | D | E | V1 | V2 | P1 | P2 | F |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 required + unverified: panel before any payment step (CheckoutModal hosts: after Continue / Agree & Continue, D11) | ✓ | ✓ | – | – | ✓ | + new | + new | + new | + new | + new | + new |
| H7 required + unverified: plan step shows first, no panel until Continue / Agree & Continue | + new | – | – | – | – | + new | + new | + new | + new | + new | – |
| H2 verified: no panel, straight to payment | ✓ | ✓ | ✓ | ✓ | ✓ | + new | + new | + new | + new | + new | + new |
| H3 not required: no panel | ✓ | ✓ | ✓ | ✓ | ✓ | + new | + new | + new | + new | + new | + new |
| H4 status 5xx: no panel (fails open) | ✓ | ✓ | – | – | ✓ | + new | + new | + new | + new | + new | + new |
| H5 status over 3s: no panel after the timeout | ✓ | ✓ | – | – | ✓ | + new | + new | + new | + new | + new | + new |
| H6 status passes, submit gets 428: panel, verify, back to payment | ✓ | ✓ | ✓ | ✓ | ✓ | + new | + new | + new | + new | + new | + new (new card) |
| R magic link's Continue returns to the host | ✓ R1 | ✓ R2 | ✓ R3 | ✓ R3 | ✓ R4 | + new R1 | + new R5 | + new R5 | + new R5 | + new R5 | + new R6 |
| K panel copy by flow | – | – | – | – | – | + new | + new | – | + new | – | + new |
| N Not now / close exits the host | (S13) | (S13) | (S13) | (S13) | (S13) | (S13) | (S13) | (S13) | (S13) | (S13) | + new |
