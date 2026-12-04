---
title: Flow node notes after
contract: 1
type: l2-adapter-pre-determined-plan-write
eyebrow: example · user-verification · send (E2)
h1: The box is split into its real calls, and each step a reader would stop at carries a stand-alone note
summary: `reserve` becomes ReserveNew, Written?, Old row's scopes?, ReserveScoped, Written?, Key held?. Only the nodes a reader would stop at carry `### <node id>` notes: English, then the node's code starting from the one line that produced its input, with an example row. Of the stop nodes only the two 429s have notes, since every other box shows its whole response. Fold 06 is deleted (its exits are the stop nodes, its logic sits in the notes); fold 03 keeps only the attribute table and is left out here.
chips: example | after | send flow
tabs: plan
---
# Plan

## Flow {#p-flow .open}
Send switches on the scope (no rules, Q3): email today, other-scope for a future case, default `required:false`. For email, `ReserveNew` gates the send; a row holding another scope takes a second write, `ReserveScoped`. Blue is new.

```flow
{
  "id": "send",
  "title": "POST verification:send (E2)",
  "caption": "Send: a conditional write gates the publish. The cooldown is written before the publish, so after a 502 the user still waits out the 30s.",
  "views": {"after": "Send (E2)"},
  "nodes": [
    {"id": "entry", "shape": "start", "name": "POST …/verification:send", "sub": "kids · SigV4", "state": "new"},
    {"id": "valid", "shape": "decision", "name": "Valid?", "sub": "domain · personId · email"},
    {"id": "bad", "shape": "stop", "name": "400 INVALID_REQUEST"},
    {"id": "scope", "name": "selectRules(domain, \"\", referrer)", "sub": "scope only, rules not run (Q3)"},
    {"id": "email", "shape": "decision", "name": "switch scope", "state": "new"},
    {"id": "other", "shape": "call", "name": "other-scope send", "sub": "a future scope's case · not built"},
    {"id": "open", "shape": "stop", "name": "200 {required:false}", "sub": "default · Q2 · send.UnknownVerificationScope"},
    {"id": "reserveNew", "shape": "call", "name": "store.ReserveNew", "sub": ["SET cooldown · expires_at if absent", "if no scopes and cooldown passed"], "state": "new"},
    {"id": "newHeld", "shape": "decision", "name": "Written?", "sub": "ConditionalCheckFailed · ALL_OLD returns the old item", "state": "new"},
    {"id": "old", "shape": "decision", "name": "Old row's scopes?", "sub": "old.scopes · old.expires_at, no extra read", "state": "new"},
    {"id": "verified", "shape": "stop", "name": "200 {verified:true}", "sub": "nothing sent", "outcome": "ok", "state": "new"},
    {"id": "cool", "shape": "stop", "name": "429 RESEND_COOLDOWN", "sub": "retry_after_seconds", "state": "new"},
    {"id": "reserveScoped", "shape": "call", "name": "store.ReserveScoped", "sub": ["SET cooldown only", "if cooldown passed and key not held"], "state": "new"},
    {"id": "scopedHeld", "shape": "decision", "name": "Written?", "sub": "ConditionalCheckFailed · ALL_OLD returns the old item", "state": "new"},
    {"id": "raced", "shape": "decision", "name": "Key held, not expired?", "sub": "old.scopes · old.expires_at, no extra read", "state": "new"},
    {"id": "racedOk", "shape": "stop", "name": "200 {verified:true}", "sub": "a verify won the race", "outcome": "ok", "state": "new"},
    {"id": "scopedCool", "shape": "stop", "name": "429 RESEND_COOLDOWN", "sub": "retry_after_seconds", "state": "new"},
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
    {"from": "email", "to": "reserveNew", "label": "email", "state": "new"},
    {"from": "email", "to": "other", "label": "other-scope"},
    {"from": "email", "to": "open", "label": "default", "state": "new"},
    {"from": "reserveNew", "to": "newHeld", "state": "new"},
    {"from": "newHeld", "to": "mint", "label": "yes", "state": "new"},
    {"from": "newHeld", "to": "old", "label": "no", "state": "new"},
    {"from": "old", "to": "cool", "label": "none", "state": "new"},
    {"from": "old", "to": "verified", "label": "key held, unexpired", "state": "new"},
    {"from": "old", "to": "reserveScoped", "label": "otherwise", "state": "new"},
    {"from": "reserveScoped", "to": "scopedHeld", "state": "new"},
    {"from": "scopedHeld", "to": "mint", "label": "yes", "state": "new"},
    {"from": "scopedHeld", "to": "raced", "label": "no", "state": "new"},
    {"from": "raced", "to": "racedOk", "label": "yes", "state": "new"},
    {"from": "raced", "to": "scopedCool", "label": "no", "state": "new"},
    {"from": "mint", "to": "publish", "state": "new"},
    {"from": "publish", "to": "queued", "state": "new"},
    {"from": "queued", "to": "done", "label": "yes", "state": "new"},
    {"from": "queued", "to": "fail", "label": "no", "state": "new"}
  ]
}
```

### entry
Kids calls the private API with SigV4 through its VPC endpoint. A request that isn't SigV4-signed, or doesn't come through the kids VPC endpoint, gets API Gateway's default 403 and never reaches the Lambda; every other exit on this chart comes from the Lambda.

```text
// kids → private API
POST /v1/dailywire.com/users/{personId}/verification:send
{"email": "a@b.com", "referrer": "/upgrade/annual"}
```

### valid
400 INVALID_REQUEST when the domain is unknown, personId is empty, email is missing or empty after trimming, `referrer` isn't a string, or the body isn't JSON. Nothing is written.

```pseudo-go lambdas/internal/user-verification/send.go
domain, err := s.validateSend(ctx, profile, req)      // 400: unknown domain, empty personId, missing/empty email
// e.g. req = {Domain: "invalid-domain.com", PersonID: "it-3f2a…", Email: "success+it-3f2a…@simulator.amazonses.com"}   ← no: 400
```

### scope
E1's `selectRules`, used only for the scope it picks; send never runs the rules (Q3). It passes `""` for the endpoint: only the payment guard sends one, and it never calls send. `referrer` is the Referer path with the query dropped. The service plan's E2 row still lists query params and is updated to match.

No case matching is the default (Q2): only possible if config changed after GET named a scope, and by then GET answers `required:false` too. It writes no row and counts `send.UnknownVerificationScope` (skipped for dw-test).

```pseudo-go lambdas/internal/user-verification/send.go
sel := profile.selectRules(domain, "", req.Referrer)   // scope only (Q3)
switch sel.scope {
case ScopeEmail:
	return s.sendEmail(ctx, req)
// case "other-scope": a future scope's send joins here.
default:                                                // Q2 → 200 {"required":false}
}
```

### reserveNew
`store` is the DynamoDB layer (`dynamostore/store.go`). `ReserveNew` claims this send for a user whose row holds no verified scope yet, which is what "new" means. "Reserve" because it claims the 30s slot before anything is sent: the conditional write is the lock, so of two sends racing, one is written and the other gets 429.

It is one `UpdateItem` on `<domain>#<personId>`, which creates the row when there is none. It sets `resend_available_at = now + 30`, and `expires_at = now + 90d` only when the row has none. DynamoDB applies it only when the row has no `scopes` and no cooldown is running. Otherwise it writes nothing and returns the row as it was through `ReturnValuesOnConditionCheckFailure = ALL_OLD`, so the diamonds below read `old` with no extra read. DynamoDB throttles are 429 THROTTLED, any other error 500 INTERNAL.

| Row before | Written? | Next | Tests |
|---|---|---|---|
| none | yes: row created, 90d expiry | mint | S5, T19 |
| no scopes, cooldown passed | yes: `expires_at` kept | mint | T21 |
| no scopes, cooldown running | no | 429 | T20 |
| holds this email's key, unexpired | no | 200 verified | T22–T24 |
| holds another scope, or this key expired | no | `ReserveScoped` | T25, T26 |

```pseudo-go lambdas/internal/user-verification/dynamostore/store.go
// ReserveNew sets the cooldown, and expires_at when absent, on a row that holds no scopes.
// A failed condition is not an error: reserved=false and old is the row as it was.
func (s *Store) ReserveNew(ctx context.Context, pk string, now int64) (old Item, reserved bool, err error) {
	_, err = s.client.UpdateItem(ctx, &dynamodb.UpdateItemInput{
		TableName:           s.table,
		Key:                 keyOf(pk),
		UpdateExpression:    "SET resend_available_at = :cool, expires_at = if_not_exists(expires_at, :exp)",
		ConditionExpression: "attribute_not_exists(scopes) AND (attribute_not_exists(resend_available_at) OR resend_available_at <= :now)",
		ExpressionAttributeValues: values(":cool", now+30, ":exp", now+90*86400, ":now", now),
		ReturnValuesOnConditionCheckFailure: types.ReturnValuesOnConditionCheckFailureAllOld,
	})
	var failed *types.ConditionalCheckFailedException
	if errors.As(err, &failed) {
		return decodeItem(failed.Item), false, nil
	}
	if err != nil {
		return Item{}, false, classify(err)   // throttleCodes → 429 THROTTLED, else 500
	}
	return Item{}, true, nil
}
```

```pseudo-go lambdas/internal/user-verification/send.go
	pk, email, now := req.Domain+"#"+req.PersonID, normalizeEmail(req.Email), s.now().Unix()
	key := ScopeEmail + ":" + email
	old, reserved, err := s.store.ReserveNew(ctx, pk, now)          // no scopes yet: cooldown + expires_at
	if err != nil {
		return SendResult{}, s.storeErr(ctx, MetricSendDynamoDBErrors, err)   // 429 · 500
	}
```

### old
`ReserveNew` failed, so it wrote nothing and handed back the row as it was (`ALL_OLD`); no extra read. "Key held" means the row's `scopes` set already contains `email:<normalised email>`, the scope key verify ADDs. A different email in `scopes` doesn't count.

```pseudo-go
old, reserved := store.ReserveNew(pk, now)       // reserved = false: the condition failed, old = the row as it was
// e.g. a verified user sending for a new address:
// old = {
//   pk:                  "dailywire.com#it-3f2a…",
//   scopes:              {"email:jane@old.com"},   // verified an earlier address
//   resend_available_at: now − 40,                 // cooldown passed
//   expires_at:          absent,                   // verified rows never expire
// }
key := "email:" + lower(trim(req.email))         // "email:jane@new.com"
held    := key ∈ old.scopes                      // false: a different email
expired := old.expires_at != absent && old.expires_at <= now
if old.scopes == empty → 429 RESEND_COOLDOWN     // no scopes, so the cooldown failed it
if held && !expired    → 200 {"verified":true}, nothing sent
else                   → ReserveScoped           // ← this row
```

### cool
`ReserveNew` failed on a row with no scopes, so a cooldown is running. Nothing is written; the row is unchanged.

`retry_after_seconds` = `old.resend_available_at − now`, 1–30. It sits beside `error`, so the handler needs a `cooldownBody` that embeds `errorBody`; no `Retry-After` header.

```pseudo-go lambdas/internal/user-verification/send.go
old, reserved, err := s.store.ReserveNew(ctx, pk, now)   // reserved = false
// e.g. old = {pk: "dailywire.com#it-3f2a…", resend_available_at: now + 18, expires_at: now + 90d}   // no scopes: sent 12s ago
return SendResult{}, CooldownError{RetryAfter: old.ResendAvailableAt - now}   // ← this row: 18
```

```text
// 429, the full Lambda proxy response (headers from handler.go jsonResponse)
HTTP/1.1 429
Content-Type: application/json
Cache-Control: no-store
{"error": {"code": "RESEND_COOLDOWN", "message": "a verification email was sent recently; retry after 18 seconds"}, "retry_after_seconds": 18}
```

### reserveScoped
Runs only after `ReserveNew` failed on a row that holds a scope, when this email's key isn't held or has expired, e.g. a verified user sending for a new address. It moves the cooldown and writes nothing else, so a row that holds a scope never gets `expires_at` and TTL can't delete an existing verification: the old email's key never ages out.

The condition repeats the cooldown check and adds "key not held and unexpired", because a verify can add the key between the two writes. Written means the cooldown moved and the email goes out. Not written means DynamoDB handed back the row as this write saw it (`ALL_OLD`), replacing the `old` from `ReserveNew`, so a verify that landed in between shows up in the next diamond. It is the send's second write, so this path costs two; every other send is one.

```text
// dynamostore/store.go · ReserveScoped
UpdateItem pk = <domain>#<personId>
  SET resend_available_at = :now_plus_30
  CONDITION attribute_exists(scopes)
        AND (attribute_not_exists(resend_available_at) OR resend_available_at <= :now)
        AND (NOT contains(scopes, :k) OR expires_at <= :now)
  ReturnValuesOnConditionCheckFailure = ALL_OLD
```

```pseudo-go lambdas/internal/user-verification/send.go
	old, reserved, err := s.store.ReserveNew(ctx, pk, now)   // reserved = false
	// e.g. old = {scopes: {"email:jane@old.com"}, resend_available_at: now − 40, expires_at: absent}, key = "email:jane@new.com"
	if !reserved && len(old.Scopes) > 0 && !old.holdsUnexpired(key, now) {
		old, reserved, err = s.store.ReserveScoped(ctx, pk, key, now) // holds a scope: cooldown only · ← this row: reserved = true
		if err != nil {
			return SendResult{}, s.storeErr(ctx, MetricSendDynamoDBErrors, err)
		}
	}
```

### raced
`ReserveScoped` failed, so it wrote nothing and handed back the row as it saw it (`ALL_OLD`); no extra read. It fails for one of two reasons: a cooldown is running, or a verify added this email's key after `ReserveNew` ran. "Key held" means `scopes` contains `email:<normalised email>`; a different email doesn't count.

The same `if !reserved` block also answers `ReserveNew` failures that skipped `ReserveScoped` (no scopes → 429, key held → 200).

```pseudo-go
old, reserved := store.ReserveScoped(pk, key, now)   // reserved = false: old = the row this write saw
// e.g. the user sent for this address 12s ago:
// old = {
//   pk:                  "dailywire.com#it-3f2a…",
//   scopes:              {"email:jane@old.com"},
//   resend_available_at: now + 18,                   // cooldown running
//   expires_at:          absent,
// }
key := "email:" + lower(trim(req.email))             // "email:jane@new.com"
held    := key ∈ old.scopes                          // false
expired := old.expires_at != absent && old.expires_at <= now
if held && !expired → 200 {"verified":true}, nothing sent   // the race: scopes would hold "email:jane@new.com"
else                → 429 RESEND_COOLDOWN, retry_after = clamp(old.resend_available_at − now, 1, 30)   // ← this row: 18
```

```pseudo-go lambdas/internal/user-verification/send.go
	if !reserved {
		if old.holdsUnexpired(key, now) {                              // key ∈ scopes, expires_at absent or ahead (Q1)
			return SendResult{Required: true, Verified: true}, nil
		}
		return SendResult{}, CooldownError{RetryAfter: old.ResendAvailableAt - now}
	}
```

### scopedCool
`ReserveScoped` failed on the cooldown: the row holds another scope and a cooldown is running (T39). Nothing is written. Same body as the first 429, with `retry_after_seconds` from this write's old row, 1–30.

```pseudo-go lambdas/internal/user-verification/send.go
old, reserved, err = s.store.ReserveScoped(ctx, pk, key, now)   // reserved = false
// e.g. old = {scopes: {"email:jane@old.com"}, resend_available_at: now + 18, expires_at: absent}
return SendResult{}, CooldownError{RetryAfter: old.ResendAvailableAt - now}   // ← this row: 18
```

```text
HTTP/1.1 429
Content-Type: application/json
Cache-Control: no-store
{"error": {"code": "RESEND_COOLDOWN", "message": "a verification email was sent recently; retry after 18 seconds"}, "retry_after_seconds": 18}
```

### mint
The magic-link token: `base64url(payload).base64url(sig)`, HMAC-SHA256 under the active key in the root secret's `user-verification.signing` (loaded at cold start), valid 24h, checked on redeem without a lookup (D4). SHA-256 is an assumption; the service plan only says "HMAC". `uid` is the row's pk, so verify writes to the row send reserved.

A root-secret error is 500 INTERNAL.

```pseudo-go lambdas/internal/user-verification/send.go
pk, email, now := req.Domain+"#"+req.PersonID, normalizeEmail(req.Email), s.now().Unix()   // "dailywire.com#abc123", "a@b.com"
token := s.tokens.Mint(Payload{UID: pk, Email: email, Purpose: "email_verify", Exp: now + 24*3600})
```

```pseudo-go lambdas/internal/user-verification/token/token.go
type Payload struct { UID, Email, Purpose string; Exp int64; Kid string }

func (k *Keys) Mint(p Payload) string {
	p.Kid = k.active
	body := b64(json(p))
	return body + "." + b64(hmacSHA256(k.byKid[p.Kid], body))
}
```

```json
{"uid": "dailywire.com#abc123", "email": "a@b.com", "purpose": "email_verify", "exp": 1795567200, "kid": "k1"}
```

### publish
One SigV4 POST of an `email_verification` message on the `email_ses` channel; notification-cdk owns the rule, route and delivery (SES plan). The link is `<landing base for domain>/verify-email?token=<payload>.<sig>`, with bases per env (Q6).

Non-200 (the missing publish policy, Q4; a 5xx; a timeout) is 502 NOTIFY_FAILED. The cooldown was written before the publish and stays, so the user still waits out the 30s.

```pseudo-go lambdas/internal/user-verification/send.go
token := s.tokens.Mint(Payload{UID: pk, Email: email, Purpose: "email_verify", Exp: now + 24*3600})   // "eyJ1aWQi….k3J9…"
err := s.notify.Publish(ctx, message(req, email, s.verifyURL(req.Domain, token), now+30))
```

```json
POST <NOTIFICATION_API_URL>
{
  "schema_version": 1,
  "idempotency_key": "dailywire:email_verification:dw-auth-service:<personId>:<resend_available_at>",
  "brand": "dailywire",
  "notification_type": "email_verification",
  "notification_channel": "email_ses",
  "recipients": [{"email": "a@b.com"}],
  "data": {"verify_url": "https://www.dailywire.com/verify-email?token=…"}
}
```

- The key changes on every send past the cooldown, so each is delivered; no `#` (the Sender reserves it).
- `brand` follows the domain: `dailywire` now, `bentkey` when bentkey.com is gated.
- A publish that timed out but queued can send two emails if the user retries after the cooldown. Acceptable.
