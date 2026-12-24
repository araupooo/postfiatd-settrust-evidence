# Postfiatd SetTrust (TrustSet) evidence pack

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`. [FAKTA] Every source claim below
was read at that commit in a local checkout and cited by
file and line. [ANALISIS] The harness is a synthetic branch
model of those citations; it does not execute postfiatd.
[ESTIMASI] No live-network quantities are estimated.

Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`, ledger `src/libxrpl/ledger/`.
SetTrust.cpp/.h and Transactor.cpp/.h are transactor-detail
files unless pathed.

## A1. Transactor, format, flags, feature gate

[FAKTA] `ttTRUST_SET` is transaction type 20, delegatable,
with no transaction feature (`uint256{}`), `noPriv`, and
`sfLimitAmount`, `sfQualityIn`, and `sfQualityOut` all
optional in the format
(`include/xrpl/protocol/detail/transactions.macro:305-313`).
The class `SetTrust` (aliased `TrustSet`) derives from
`Transactor`, uses a `Normal` consequences factory, and
declares `getFlagsMask`, `preflight`, `checkPermission`,
`preclaim`, and `doApply`, with no `checkExtraFeatures` or
`calculateBaseFee` override (`SetTrust.h:29-54`).
[FAKTA] `invokePreflight` returns `temDISABLED` when the
transaction type's feature is not enabled, then when
`checkExtraFeatures` fails, then flag-mask preflight, then
`T::preflight` (`Transactor.h:412-431`). With no tx feature
and the base `checkExtraFeatures` returning true
(`Transactor.h:376-379`), TrustSet has no amendment gate of
its own at this layer; individual behaviours below are
gated separately (deep freeze, disallow-incoming, self
lines, pseudo-accounts).
[FAKTA] `getFlagsMask` returns `tfTrustSetMask`
(`SetTrust.cpp:70-74`): every bit outside `tfUniversal`,
`tfSetfAuth` (0x00010000), `tfSetNoRipple` (0x00020000),
`tfClearNoRipple` (0x00040000), `tfSetFreeze` (0x00100000),
`tfClearFreeze` (0x00200000), `tfSetDeepFreeze`
(0x00400000), and `tfClearDeepFreeze` (0x00800000) is
masked invalid (`include/xrpl/protocol/TxFlags.h:115-124`),
and a masked flag returns `temINVALID_FLAG` in preflight0
(`Transactor.cpp:87-93`).
[FAKTA] Field numbers: `sfLimitAmount` is AMOUNT field 3,
`sfBalance` AMOUNT 2, `sfLowLimit` AMOUNT 6, `sfHighLimit`
AMOUNT 7 (`include/xrpl/protocol/detail/sfields.macro:253-258`);
`sfQualityIn` UINT32 20, `sfQualityOut` UINT32 21,
`sfLowQualityIn` 18, `sfLowQualityOut` 19,
`sfHighQualityIn` 16, `sfHighQualityOut` 17
(`sfields.macro:84-89`); `sfLowNode` UINT64 7 and
`sfHighNode` UINT64 8 (`sfields.macro:145-146`).

## A2. Trust-line ledger object

[FAKTA] The line object is `ltRIPPLE_STATE` (0x0072) with
required `sfBalance`, `sfLowLimit`, `sfHighLimit`,
`sfPreviousTxnID`, `sfPreviousTxnLgrSeq` and optional
`sfLowNode`, `sfLowQualityIn`, `sfLowQualityOut`,
`sfHighNode`, `sfHighQualityIn`, `sfHighQualityOut`
(`include/xrpl/protocol/detail/ledger_entries.macro:295-307`).
[FAKTA] Its keylet hashes the trust-line namespace with the
two accounts in canonical (min, max) order and the
currency, so both sides name the same object
(`src/libxrpl/protocol/Indexes.cpp:246-273`).
[ANALISIS] One line per unordered account pair per currency
follows from that key; the low/high side of an account is
decided by account-ID ordering (`bHigh = account > dst`,
`SetTrust.cpp:377-378`), not by who issued the currency.
[FAKTA] Line flags (`include/xrpl/protocol/LedgerFormats.h:159-168`):
`lsfLowReserve` 0x00010000, `lsfHighReserve` 0x00020000,
`lsfLowAuth` 0x00040000, `lsfHighAuth` 0x00080000,
`lsfLowNoRipple` 0x00100000, `lsfHighNoRipple` 0x00200000,
`lsfLowFreeze` 0x00400000, `lsfHighFreeze` 0x00800000,
`lsfLowDeepFreeze` 0x02000000, `lsfHighDeepFreeze`
0x04000000. Account flags used below: `lsfRequireAuth`
0x00040000, `lsfNoFreeze` 0x00200000, `lsfDefaultRipple`
0x00800000, `lsfDisallowIncomingTrustline` 0x20000000
(`LedgerFormats.h:128-147`).

## A3. Preflight: limit amount, quality, flags

[FAKTA] Deep-freeze flags are in the mask but invalid
without `featureDeepFreeze` (declared supported,
default-yes, `include/xrpl/protocol/detail/features.macro:58`):
either deep-freeze flag returns `temINVALID_FLAG`
(`SetTrust.cpp:84-92`).
[FAKTA] The limit amount is read unconditionally
(`SetTrust.cpp:94`) despite being format-optional (A1).
Checks run in source order: not `isLegalNet` (a native
amount above the maximum native mantissa;
`include/xrpl/protocol/STAmount.h:633-636`) returns
`temBAD_AMOUNT` (`SetTrust.cpp:96-97`); a native (XRP)
limit returns `temBAD_LIMIT` (`SetTrust.cpp:99-104`); the
bad-currency sentinel returns `temBAD_CURRENCY`
(`SetTrust.cpp:106-110`); a negative limit returns
`temBAD_LIMIT`, while a zero limit passes
(`SetTrust.cpp:112-116`); a missing or no-account issuer
(the counterparty is carried as the limit amount's issuer)
returns `temDST_NEEDED` (`SetTrust.cpp:118-125`).
Otherwise preflight returns `tesSUCCESS`
(`SetTrust.cpp:127`).
[FAKTA] `sfQualityIn`/`sfQualityOut` are not validated in
preflight; they are read in `doApply` by field presence,
defaulting to 0, and a present `sfQualityOut` equal to
`QUALITY_ONE` (1,000,000,000,
`include/xrpl/protocol/Quality.h:102`) is normalized to 0
(`SetTrust.cpp:370-372,408-413`). No equivalent input
normalization is applied to `sfQualityIn` there.

## A4. Delegate permission, preclaim: issuer, auth, freeze

[FAKTA] `checkPermission` (`SetTrust.cpp:130-191`): no
delegate returns `tesSUCCESS`; a delegate with no delegate
object returns `tecNO_DELEGATE_PERMISSION`; a general
transaction permission returns `tesSUCCESS`
(`SetTrust.cpp:133-144`). Otherwise only granular
TrustlineAuthorize/Freeze/Unfreeze permissions are
supported: any flag outside `tfUniversal | tfSetfAuth |
tfSetFreeze | tfClearFreeze`
(`include/xrpl/protocol/TxFlags.h:125`) or any quality
field returns `tecNO_DELEGATE_PERMISSION`, as does a
non-existent line, so granular permissions cannot create a
line (`SetTrust.cpp:146-164`). Each of `tfSetfAuth`,
`tfSetFreeze`, `tfClearFreeze` needs its granular
permission, and the limit must be unchanged (compared with
the issuer rewritten to the account), else
`tecNO_DELEGATE_PERMISSION` (`SetTrust.cpp:166-190`).
[FAKTA] Preclaim (`SetTrust.cpp:193-363`) runs in source
order. A missing sender account returns `terNO_ACCOUNT`
(`SetTrust.cpp:196-200`). `tfSetfAuth` without
`lsfRequireAuth` on the sender returns
`tefNO_AUTH_REQUIRED` (`SetTrust.cpp:202-210`).
[FAKTA] Self lines: with `fixTrustLinesToSelf` (supported,
default-yes, `features.macro:95`) a limit issuer equal to
the sender returns `temDST_IS_SRC`; without it, the same
result applies only when no self line exists, and an
existing self line passes so `doApply` can clean it up
(`SetTrust.cpp:217-239`).
[FAKTA] A missing destination account returns `tecNO_DST`
only when `featureDisallowIncoming` (supported,
default-yes, `features.macro:92`), AMM is enabled
(`featureAMM` and `fixUniversalNumber`,
`src/libxrpl/protocol/AMMCore.cpp:128-132`), or
`featureSingleAssetVault` (supported, default-no,
`features.macro:52`) is enabled; otherwise preclaim
passes a missing destination (`SetTrust.cpp:241-247`).
[FAKTA] With `featureDisallowIncoming`, a destination
carrying `lsfDisallowIncomingTrustline` returns
`tecNO_PERMISSION`, except that `fixDisallowIncomingV1`
(supported, default-yes, `features.macro:83`) allows the
TrustSet when the line already exists
(`SetTrust.cpp:249-268`).
[FAKTA] Pseudo-account destinations are restricted without
an amendment gate in this block (`SetTrust.cpp:270-308`).
For an AMM pseudo-account (`sfAMMID` present): an existing
line passes; otherwise a missing AMM object returns
`tecINTERNAL`, an empty pool (zero LP-token balance)
returns `tecAMM_EMPTY`, and a currency other than the
LP-token currency returns `tecNO_PERMISSION`. For a vault
or loan-broker pseudo-account (`sfVaultID`/
`sfLoanBrokerID`), only an existing line passes, else
`tecNO_PERMISSION`. Any other pseudo-account returns
`tecPSEUDO_ACCOUNT`.
[FAKTA] Freeze invariants are checked only under
`featureDeepFreeze` (`SetTrust.cpp:310-360`): `lsfNoFreeze`
on the sender with `tfSetFreeze` or `tfSetDeepFreeze`
returns `tecNO_PERMISSION`; setting and clearing freeze or
deep freeze in one transaction returns
`tecNO_PERMISSION`; and the computed end state (via
`computeFreezeFlags`, `SetTrust.cpp:34-64`) must not be
deep-frozen without being frozen, which rejects both
setting deep freeze on an unfrozen line and clearing plain
freeze while deep-frozen. Setting freeze and deep freeze
together, deep-freezing an already frozen line, and
clearing both together pass this check.
[ANALISIS] Without `featureDeepFreeze`, plain freeze flag
combinations are not invariant-checked in preclaim; the
deep-freeze flags themselves already failed preflight
(A3), and `computeFreezeFlags` makes simultaneous
set+clear a no-op in `doApply` (A5).

## A5. Apply: creation, deletion, reserve, quality effects

[FAKTA] `doApply` (`SetTrust.cpp:365-749`) first handles a
legacy self line when `fixTrustLinesToSelf` is off by
deleting it through `trustDelete` (`SetTrust.cpp:427-440`),
then returns `tecNO_DST` for a missing destination
account regardless of the preclaim gate
(`SetTrust.cpp:442-449`). The stored limit has its issuer
rewritten to the sender (`SetTrust.cpp:451-452`).
[FAKTA] Reserve to create a line is zero while the sender
owns fewer than two items, else
`accountReserve(ownerCount + 1)` = reserve base plus
(ownerCount + 1) increments (`SetTrust.cpp:384-406`;
`include/xrpl/protocol/Fees.h:49-52`), and is not scaled
by load (`SetTrust.cpp:679,709-710`).
[FAKTA] Creation (no existing line): a zero limit with
default/absent qualities and no `tfSetfAuth` returns
`tecNO_LINE_REDUNDANT` — freeze and no-ripple flags do not
prevent this (`SetTrust.cpp:696-708`). Prior balance below
the creation reserve returns `tecNO_LINE_INSUF_RESERVE`
(`SetTrust.cpp:709-718`). Otherwise `trustCreate` is
called with zero balance, the rewritten limit, qualities,
auth as-is, no-ripple only when set-and-not-cleared,
freeze only when set-and-not-cleared, and deep freeze
as-is (`SetTrust.cpp:719-746`).
[FAKTA] `trustCreate` (`src/libxrpl/ledger/View.cpp:1658-1782`)
inserts the ltRIPPLE_STATE, links it into both owner
directories (`tecDIR_FULL` on failure, low side first),
records `sfLowNode`/`sfHighNode`, sets the creator side's
limit and a zero limit for the peer, stores each quality
only when non-zero, sets the creator side's reserve flag
plus any auth/no-ripple/freeze/deep-freeze flags, adds the
peer's no-ripple flag when the peer lacks
`lsfDefaultRipple`, increments only the creator's owner
count, and stores the balance signed from the low side
(`View.cpp:1692-1781`); a missing peer account is
`tecNO_TARGET` (`View.cpp:1723-1725`).
[FAKTA] Existing line: `sfBalance` is the low side's
balance and the high side's is its negation
(`SetTrust.cpp:476-477`); only the sender side's limit is
overwritten (`SetTrust.cpp:483-489`). Quality handling per
side: absent field retains the stored value, a non-zero
value sets the field, and zero clears the field
(`SetTrust.cpp:495-527,539-571`). A stored quality-in of
`QUALITY_ONE` is kept in the field but treated as 0 in the
local reserve computation, as is quality-out
(`SetTrust.cpp:529-533,601-605`); combined with A3, a
present quality-out of `QUALITY_ONE` clears the field,
while quality-in of `QUALITY_ONE` stores it.
[FAKTA] No-ripple: set-and-not-cleared sets the sender
side's flag only when its balance is non-negative; on a
negative balance it returns `tecNO_PERMISSION` under
`fix1578` (supported, default-yes, `features.macro:116`)
and otherwise leaves the flag unset. Clear-and-not-set
clears the flag; both together change nothing
(`SetTrust.cpp:576-588`). Freeze/deep-freeze flags go
through `computeFreezeFlags` with the sender's
`lsfNoFreeze` (`SetTrust.cpp:590-599`), and `tfSetfAuth`
sets the sender side's auth flag (`SetTrust.cpp:630-633`).
[FAKTA] Reserve/owner-count on an existing line: a side's
reserve is set when it has a non-zero quality in or out,
its no-ripple flag state differs from its account's
`lsfDefaultRipple`, its freeze flag is set, its limit is
non-zero, or its balance is positive
(`SetTrust.cpp:607-627`). Transitions adjust that side's
owner count by +1 (reserve flag set) or -1 (cleared), for
either or both sides (`SetTrust.cpp:635-667`).
[ANALISIS] Auth and deep-freeze flags alone do not appear
in that reserve-set formula; deep freeze normally arrives
with plain freeze, which does.
[FAKTA] If both sides are default (neither reserve-set) or
the currency is the bad-currency sentinel, the line is
deleted via `trustDelete` (`SetTrust.cpp:672-678`), which
removes both owner-directory entries (`tefBAD_LEDGER` on
failure) and erases the object
(`src/libxrpl/ledger/View.cpp:1885-1923`). Else, when the
sender's own reserve newly increases and prior balance is
below the creation reserve, the result is
`tecINSUF_RESERVE_LINE`; otherwise the line is updated and
`tesSUCCESS` returned (`SetTrust.cpp:679-694,748`).

## A6. Result codes and negative cases

[FAKTA] Malformed-class (preflight): `temINVALID_FLAG`
(flag mask or deep-freeze flags without the amendment),
`temBAD_AMOUNT`, `temBAD_LIMIT`, `temBAD_CURRENCY`,
`temDST_NEEDED` (A1, A3; declarations at
`include/xrpl/protocol/TER.h:89-94,109,111`), plus
`temDST_IS_SRC` from preclaim self-line handling
(`TER.h:108`). `temDISABLED` is not reachable from
TrustSet's own gate (A1).
[FAKTA] Claim-class: `tecNO_DST` (124),
`tecNO_LINE_INSUF_RESERVE` (126), `tecNO_LINE_REDUNDANT`
(127), `tecINSUF_RESERVE_LINE` (122), `tecNO_PERMISSION`
(139), `tecINTERNAL` (144), `tecAMM_EMPTY` (166),
`tecPSEUDO_ACCOUNT` (196), `tecNO_DELEGATE_PERMISSION`
(198) (`TER.h:288-293,305,310,332,362,364`), plus
passthrough `tecDIR_FULL` (121) and `tecNO_TARGET` (138)
from `trustCreate` (`TER.h:287,304`), retryable
`terNO_ACCOUNT` (`TER.h:217`), and failure-class
`tefNO_AUTH_REQUIRED` and `tefBAD_LEDGER`
(`TER.h:170,174`).
[ANALISIS] Negative-case summary: native, negative, or
bad-currency limit, missing issuer, deep-freeze flags
before the amendment, auth without RequireAuth, self
lines, disallowed incoming lines, pseudo-account lines
outside the AMM-LP/existing-line exceptions, freeze
invariant violations, redundant default creation, and
insufficient reserve all fail before a line is created or
updated (A3-A5); a line returned to full defaults on both
sides is deleted rather than kept.

## What this does not prove

- The harness is a synthetic branch model of the cited
  lines; it does not execute postfiatd, `trustCreate`/
  `trustDelete` directory mechanics, delegate-object or
  granular-permission loading, STAmount mantissa/exponent
  limits, or ledger insertion, and does not observe a
  ledger.
- Reserve amounts are modelled with illustrative base and
  increment values; the fee schedule of any live network
  is not established.
- Amendment enablement (`featureDeepFreeze`,
  `fixTrustLinesToSelf`, `featureDisallowIncoming`,
  `fixDisallowIncomingV1`, `featureSingleAssetVault`,
  `fix1578`, AMM enablement) on any live network is not
  established; both branches are documented from source
  where the code has them.
- How `checkPermission` is invoked by the apply pipeline,
  and general delegate permission semantics beyond the
  cited function, are not modelled.
- Payments, offer crossing, rippling, freeze enforcement
  on other transaction types, and invariant checkers over
  trust-line state are out of scope.
