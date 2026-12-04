---
title: Flow node notes before
contract: 1
type: l2-adapter-pre-determined-plan-write
eyebrow: example · user-verification · send (E2)
h1: One box hides two conditional writes; the reader digs through work folds to learn what it does
summary: The `reserve` box names two store calls and two sub-lines. What they write, when each runs, and where the next diamonds get their inputs live in folds 03 and 06, which the chart never points to.
chips: example | before | send flow
tabs: plan
---
# Plan

## Flow {#p-flow .open}
Send switches on the scope (no rules, Q3): email today, other-scope for a future case, default `required:false`. For email, one conditional write is both the cooldown and the already-verified check. Blue is new; plain reuses E1.

```flow
{
  "id": "send",
  "title": "POST verification:send (E2)",
  "caption": "Send: one conditional write gates the publish. The cooldown is written before the publish, so after a 502 the user still waits out the 30s.",
  "views": {"after": "Send (E2)"},
  "nodes": [
    {"id": "entry", "shape": "start", "name": "POST …/verification:send", "sub": "kids · SigV4", "state": "new"},
    {"id": "valid", "shape": "decision", "name": "Valid?", "sub": "domain · personId · email"},
    {"id": "bad", "shape": "stop", "name": "400 INVALID_REQUEST"},
    {"id": "scope", "name": "selectRules(domain, \"\", referrer)", "sub": "scope only, rules not run (Q3)"},
    {"id": "email", "shape": "decision", "name": "switch scope", "state": "new"},
    {"id": "other", "shape": "call", "name": "other-scope send", "sub": "a future scope's case · not built"},
    {"id": "open", "shape": "stop", "name": "200 {required:false}", "sub": "default · Q2 · send.UnknownVerificationScope"},
    {"id": "reserve", "shape": "call", "name": "store.ReserveNew / ReserveScoped", "sub": ["no scopes: cooldown + expires_at", "holds a scope: cooldown only"], "state": "new"},
    {"id": "held", "shape": "decision", "name": "Condition held?", "state": "new"},
    {"id": "known", "shape": "decision", "name": "Key held, not expired?", "sub": "from old item", "state": "new"},
    {"id": "verified", "shape": "stop", "name": "200 {verified:true}", "sub": "nothing sent", "outcome": "ok", "state": "new"},
    {"id": "cool", "shape": "stop", "name": "429 RESEND_COOLDOWN", "sub": "retry_after_seconds", "state": "new"},
    {"id": "mint", "name": "token.Mint", "sub": "HMAC-SHA256 · exp 24h", "state": "new"},
    {"id": "publish", "shape": "call", "name": "notificationapi.Publish", "sub": "SigV4 · email_verification", "state": "new"},
    {"id": "queued", "shape": "decision", "name": "200?", "state": "new"},
    {"id": "fail", "shape": "stop", "name": "502 NOTIFY_FAILED", "sub": "cooldown stays", "state": "new"},
    {"id": "done", "shape": "stop", "name": "202 {retry_after_seconds:30}", "outcome": "ok", "state": "new"}
  ],
  "edges": [
    {"from": "entry", "to": "valid"},
    {"from": "valid", "to": "scope", "label": "yes"},
    {"from": "valid", "to": "bad", "label": "no"},
    {"from": "scope", "to": "email"},
    {"from": "email", "to": "reserve", "label": "email", "state": "new"},
    {"from": "email", "to": "other", "label": "other-scope"},
    {"from": "email", "to": "open", "label": "default", "state": "new"},
    {"from": "reserve", "to": "held", "state": "new"},
    {"from": "held", "to": "mint", "label": "yes", "state": "new"},
    {"from": "held", "to": "known", "label": "no", "state": "new"},
    {"from": "known", "to": "verified", "label": "yes", "state": "new"},
    {"from": "known", "to": "cool", "label": "no", "state": "new", "exit": "down"},
    {"from": "mint", "to": "publish", "state": "new"},
    {"from": "publish", "to": "queued", "state": "new"},
    {"from": "queued", "to": "done", "label": "yes", "state": "new"},
    {"from": "queued", "to": "fail", "label": "no", "state": "new"}
  ]
}
```

## 03 Table writes and expiry {#p-03}
What `ReserveNew` and `ReserveScoped` actually do, far from the box that names them.

```text
// send (E2) · store.ReserveNew: no row, or a row with no scopes
UpdateItem pk = <domain>#<personId>
  SET resend_available_at = :now_plus_30,
      expires_at = if_not_exists(expires_at, :now_plus_90d)
  CONDITION attribute_not_exists(scopes)
        AND (attribute_not_exists(resend_available_at) OR resend_available_at <= :now)
  ReturnValuesOnConditionCheckFailure = ALL_OLD
// ConditionalCheckFailed, by the old item:
//   no scopes                                     → 429 RESEND_COOLDOWN
//   :k ∈ scopes AND (expires_at absent OR > now)  → 200 {"verified":true}
//   any other scopes                              → ReserveScoped

// send (E2) · store.ReserveScoped: the row holds a scope, so expires_at is never written
UpdateItem pk = <domain>#<personId>
  SET resend_available_at = :now_plus_30
  CONDITION attribute_exists(scopes)
        AND (attribute_not_exists(resend_available_at) OR resend_available_at <= :now)
        AND (NOT contains(scopes, :k) OR expires_at <= :now)
  ReturnValuesOnConditionCheckFailure = ALL_OLD
// ConditionalCheckFailed: :k held and not expired → 200 (a verify won the race), otherwise → 429

// verify (E3) · store.AddScope
UpdateItem pk = <token.uid>
  ADD scopes :k
  SET updated_at = :now_iso
  REMOVE expires_at
```

## 06 Send use case (E2) {#p-06}
The only place that shows `ReserveScoped` runs after `ReserveNew` fails.

```pseudo-go lambdas/internal/user-verification/send.go
func (s *Service) Send(ctx context.Context, req SendRequest) (SendResult, error) {
	domain, err := s.validateSend(ctx, profile, req)      // 400: unknown domain, empty personId, missing/empty email
	sel := profile.selectRules(domain, "", req.Referrer)   // scope only (Q3)
	switch sel.scope {
	case ScopeEmail:
		return s.sendEmail(ctx, req)
	// case "other-scope": a future scope's send joins here.
	default:                                                // Q2
		s.countConfigMetric(ctx, req.Domain, MetricSendUnknownScope)
		return SendResult{Required: false}, nil
	}
}

func (s *Service) sendEmail(ctx context.Context, req SendRequest) (SendResult, error) {
	pk, email, now := req.Domain+"#"+req.PersonID, normalizeEmail(req.Email), s.now().Unix()
	key := ScopeEmail + ":" + email
	old, reserved, err := s.store.ReserveNew(ctx, pk, now)          // no scopes yet: cooldown + expires_at
	if err != nil {
		return SendResult{}, s.storeErr(ctx, MetricSendDynamoDBErrors, err)   // 429 · 500
	}
	if !reserved && len(old.Scopes) > 0 && !old.holdsUnexpired(key, now) {
		old, reserved, err = s.store.ReserveScoped(ctx, pk, key, now) // holds a scope: cooldown only
		if err != nil {
			return SendResult{}, s.storeErr(ctx, MetricSendDynamoDBErrors, err)
		}
	}
	if !reserved {
		if old.holdsUnexpired(key, now) {                              // key ∈ scopes, expires_at absent or ahead (Q1)
			return SendResult{Required: true, Verified: true}, nil
		}
		return SendResult{}, CooldownError{RetryAfter: old.ResendAvailableAt - now}
	}
	token := s.tokens.Mint(Payload{UID: pk, Email: email, Purpose: "email_verify", Exp: now + 24*3600})
	if err := s.notify.Publish(ctx, message(req, email, s.verifyURL(req.Domain, token), now+30)); err != nil {
		return SendResult{}, fmt.Errorf("%w: %w", ErrNotifyFailed, err)   // cooldown stays
	}
	return SendResult{Required: true, Queued: true, RetryAfter: 30}, nil
}
```
