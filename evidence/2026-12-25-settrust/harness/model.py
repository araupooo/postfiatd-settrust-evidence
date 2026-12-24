#!/usr/bin/env python3
"""Synthetic offline model of SetTrust (TrustSet) branches at pinned
postfiatd 0085a1ff885d6a446369cf73a4430f75af22be55. Does not execute
postfiatd and does not observe a ledger."""
import hashlib, json, sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
# transactions.macro:305-313; ledger_entries.macro:295-307
TX_TYPE = 20
LT_RIPPLE_STATE = 0x0072
LINE_FIELDS = ("sfBalance", "sfLowLimit", "sfHighLimit",
               "sfPreviousTxnID", "sfPreviousTxnLgrSeq", "sfLowNode",
               "sfLowQualityIn", "sfLowQualityOut", "sfHighNode",
               "sfHighQualityIn", "sfHighQualityOut")
QUALITY_ONE = 1_000_000_000  # Quality.h:102
# TxFlags.h:115-125 (tfUniversal modelled as its two bits' stand-in:
# only mask membership matters here)
TF_UNIVERSAL = 0x80000000
TF_SETF_AUTH = 0x00010000
TF_SET_NO_RIPPLE = 0x00020000
TF_CLEAR_NO_RIPPLE = 0x00040000
TF_SET_FREEZE = 0x00100000
TF_CLEAR_FREEZE = 0x00200000
TF_SET_DEEP_FREEZE = 0x00400000
TF_CLEAR_DEEP_FREEZE = 0x00800000
TF_TRUST_SET_MASK = ~(TF_UNIVERSAL | TF_SETF_AUTH | TF_SET_NO_RIPPLE |
                      TF_CLEAR_NO_RIPPLE | TF_SET_FREEZE |
                      TF_CLEAR_FREEZE | TF_SET_DEEP_FREEZE |
                      TF_CLEAR_DEEP_FREEZE)
TF_TRUST_SET_PERMISSION_MASK = ~(TF_UNIVERSAL | TF_SETF_AUTH |
                                 TF_SET_FREEZE | TF_CLEAR_FREEZE)
# LedgerFormats.h:128-168
LSF_REQUIRE_AUTH = 0x00040000
LSF_NO_FREEZE = 0x00200000
LSF_DEFAULT_RIPPLE = 0x00800000
LSF_DISALLOW_INCOMING_TRUSTLINE = 0x20000000
LSF_LOW_RESERVE = 0x00010000
LSF_HIGH_RESERVE = 0x00020000
LSF_LOW_AUTH = 0x00040000
LSF_HIGH_AUTH = 0x00080000
LSF_LOW_NO_RIPPLE = 0x00100000
LSF_HIGH_NO_RIPPLE = 0x00200000
LSF_LOW_FREEZE = 0x00400000
LSF_HIGH_FREEZE = 0x00800000
LSF_LOW_DEEP_FREEZE = 0x02000000
LSF_HIGH_DEEP_FREEZE = 0x04000000

def compute_freeze_flags(u_flags, b_high, b_no_freeze, b_set_freeze,
                         b_clear_freeze, b_set_deep, b_clear_deep):
    # SetTrust.cpp:34-64
    if b_set_freeze and not b_clear_freeze and not b_no_freeze:
        u_flags |= LSF_HIGH_FREEZE if b_high else LSF_LOW_FREEZE
    elif b_clear_freeze and not b_set_freeze:
        u_flags &= ~(LSF_HIGH_FREEZE if b_high else LSF_LOW_FREEZE)
    if b_set_deep and not b_clear_deep and not b_no_freeze:
        u_flags |= LSF_HIGH_DEEP_FREEZE if b_high else LSF_LOW_DEEP_FREEZE
    elif b_clear_deep and not b_set_deep:
        u_flags &= ~(LSF_HIGH_DEEP_FREEZE if b_high
                     else LSF_LOW_DEEP_FREEZE)
    return u_flags

def preflight(flags=0, deep_freeze_feature=True, legal_net=True,
              native=False, bad_currency=False, limit=100,
              issuer_present=True):
    # invokePreflight Transactor.h:412-431: no tx feature
    # (transactions.macro:308 uint256{}), base checkExtraFeatures
    # true (Transactor.h:376-379, no override in SetTrust.h:29-52),
    # flag mask via preflight1/preflight0 (Transactor.cpp:87-93),
    # then SetTrust::preflight (SetTrust.cpp:76-128).
    if flags & TF_TRUST_SET_MASK & 0xFFFFFFFF:
        return "temINVALID_FLAG"
    if not deep_freeze_feature and flags & (TF_SET_DEEP_FREEZE |
                                            TF_CLEAR_DEEP_FREEZE):
        return "temINVALID_FLAG"  # 84-92
    if not legal_net:  # 96-97; isLegalNet STAmount.h:633-636
        return "temBAD_AMOUNT"
    if native:  # 99-104
        return "temBAD_LIMIT"
    if bad_currency:  # 106-110
        return "temBAD_CURRENCY"
    if limit < 0:  # 112-116; zero passes
        return "temBAD_LIMIT"
    if not issuer_present:  # 119-125
        return "temDST_NEEDED"
    return "tesSUCCESS"  # 127

def check_permission(delegate=False, delegate_exists=True,
                     general_grant=False, flags=0,
                     quality_in_present=False, quality_out_present=False,
                     line_exists=True, granular=(), cur_limit=100,
                     new_limit=100):
    # SetTrust.cpp:130-191
    if not delegate:  # 133-135
        return "tesSUCCESS"
    if not delegate_exists:  # 137-141
        return "tecNO_DELEGATE_PERMISSION"
    if general_grant:  # 143-144
        return "tesSUCCESS"
    if flags & TF_TRUST_SET_PERMISSION_MASK & 0xFFFFFFFF:  # 151-152
        return "tecNO_DELEGATE_PERMISSION"
    if quality_in_present or quality_out_present:  # 154-155
        return "tecNO_DELEGATE_PERMISSION"
    if not line_exists:  # 158-164
        return "tecNO_DELEGATE_PERMISSION"
    if flags & TF_SETF_AUTH and "TrustlineAuthorize" not in granular:
        return "tecNO_DELEGATE_PERMISSION"  # 169-171
    if flags & TF_SET_FREEZE and "TrustlineFreeze" not in granular:
        return "tecNO_DELEGATE_PERMISSION"  # 172-173
    if flags & TF_CLEAR_FREEZE and "TrustlineUnfreeze" not in granular:
        return "tecNO_DELEGATE_PERMISSION"  # 174-176
    if cur_limit != new_limit:  # 180-188 (issuer rewritten to account)
        return "tecNO_DELEGATE_PERMISSION"
    return "tesSUCCESS"  # 190

def preclaim(account_exists=True, flags=0, require_auth=False,
             self_dst=False, fix_trust_lines_to_self=True,
             line_exists=False, dst_exists=True,
             disallow_incoming_feature=False, amm_enabled=False,
             single_asset_vault=False, disallow_incoming_flag=False,
             fix_disallow_incoming_v1=False,
             dst_pseudo=None, amm_exists=True, lp_balance=10,
             lp_currency_matches=True,
             deep_freeze_feature=True, no_freeze=False,
             b_high=False, line_flags=0):
    # SetTrust.cpp:193-363, checks in source order.
    if not account_exists:  # 198-200
        return "terNO_ACCOUNT"
    if flags & TF_SETF_AUTH and not require_auth:  # 204-210
        return "tefNO_AUTH_REQUIRED"
    if self_dst:
        if fix_trust_lines_to_self:  # 217-221
            return "temDST_IS_SRC"
        if not line_exists:  # 224-237
            return "temDST_IS_SRC"
        # existing self line passes; doApply cleans it up
    if (disallow_incoming_feature or amm_enabled or
            single_asset_vault) and not dst_exists:  # 242-247
        return "tecNO_DST"
    if disallow_incoming_feature and dst_exists and \
            disallow_incoming_flag:  # 251-267
        if fix_disallow_incoming_v1 and line_exists:
            pass
        else:
            return "tecNO_PERMISSION"
    if dst_exists and dst_pseudo:  # 274-308, not amendment-gated
        if dst_pseudo == "amm":  # sfAMMID present, 278-297
            if line_exists:
                pass
            elif amm_exists:
                if lp_balance == 0:
                    return "tecAMM_EMPTY"
                if not lp_currency_matches:
                    return "tecNO_PERMISSION"
            else:
                return "tecINTERNAL"
        elif dst_pseudo in ("vault", "loan_broker"):  # 298-305
            if not line_exists:
                return "tecNO_PERMISSION"
        else:  # 306-307
            return "tecPSEUDO_ACCOUNT"
    if deep_freeze_feature:  # 310-360
        b_set_freeze = bool(flags & TF_SET_FREEZE)
        b_set_deep = bool(flags & TF_SET_DEEP_FREEZE)
        b_clear_freeze = bool(flags & TF_CLEAR_FREEZE)
        b_clear_deep = bool(flags & TF_CLEAR_DEEP_FREEZE)
        if no_freeze and (b_set_freeze or b_set_deep):  # 313-321
            return "tecNO_PERMISSION"
        if (b_set_freeze or b_set_deep) and \
                (b_clear_freeze or b_clear_deep):  # 323-331
            return "tecNO_PERMISSION"
        u_flags = compute_freeze_flags(
            line_flags if line_exists else 0, b_high, no_freeze,
            b_set_freeze, b_clear_freeze, b_set_deep, b_clear_deep)
        frozen = u_flags & (LSF_HIGH_FREEZE if b_high else LSF_LOW_FREEZE)
        deep = u_flags & (LSF_HIGH_DEEP_FREEZE if b_high
                          else LSF_LOW_DEEP_FREEZE)
        if deep and not frozen:  # 349-359
            return "tecNO_PERMISSION"
    return "tesSUCCESS"  # 362

def reserve_create(owner_count, reserve=10_000_000, increment=2_000_000):
    # SetTrust.cpp:404-406; accountReserve Fees.h:49-52
    if owner_count < 2:
        return 0
    return reserve + (owner_count + 1) * increment

def trust_create(b_high=False, peer_default_ripple=True, b_auth=False,
                 b_no_ripple=False, b_freeze=False, b_deep_freeze=False,
                 limit=100, quality_in=0, quality_out=0, balance=0,
                 low_dir_full=False, high_dir_full=False,
                 peer_exists=True):
    # View.cpp:1658-1782 (libxrpl/ledger). bSetHigh == b_high here
    # because SetTrust passes saLimitAllow with issuer = account
    # (SetTrust.cpp:451-452, 730-745), so bSetDst is false.
    if low_dir_full or high_dir_full:  # 1695-1709, low dir first
        return {"result": "tecDIR_FULL"}
    if not peer_exists:  # 1723-1725
        return {"result": "tecNO_TARGET"}
    u_flags = LSF_HIGH_RESERVE if b_high else LSF_LOW_RESERVE  # 1746
    if b_auth:
        u_flags |= LSF_HIGH_AUTH if b_high else LSF_LOW_AUTH
    if b_no_ripple:
        u_flags |= LSF_HIGH_NO_RIPPLE if b_high else LSF_LOW_NO_RIPPLE
    if b_freeze:
        u_flags |= LSF_HIGH_FREEZE if b_high else LSF_LOW_FREEZE
    if b_deep_freeze:
        u_flags |= (LSF_HIGH_DEEP_FREEZE if b_high
                    else LSF_LOW_DEEP_FREEZE)
    if not peer_default_ripple:  # 1765-1769: peer side no-ripple
        u_flags |= LSF_LOW_NO_RIPPLE if b_high else LSF_HIGH_NO_RIPPLE
    line = {"sfLowLimit": 0 if b_high else limit,
            "sfHighLimit": limit if b_high else 0,
            "sfBalance": -balance if b_high else balance,
            "sfFlags": u_flags}
    if quality_in:  # 1738-1740, stored only when non-zero
        line["sfHighQualityIn" if b_high else "sfLowQualityIn"] = \
            quality_in
    if quality_out:  # 1742-1744
        line["sfHighQualityOut" if b_high else "sfLowQualityOut"] = \
            quality_out
    # adjustOwnerCount(view, sleAccount, 1) View.cpp:1772: creator only
    return {"result": "tesSUCCESS", "line": line,
            "owner_delta_creator": 1, "owner_delta_peer": 0}

def trust_delete(low_dir_remove_ok=True, high_dir_remove_ok=True):
    # View.cpp:1885-1923
    if not low_dir_remove_ok:
        return "tefBAD_LEDGER"
    if not high_dir_remove_ok:
        return "tefBAD_LEDGER"
    return "tesSUCCESS"  # view.erase, then tesSUCCESS

def do_apply_create(limit=100, quality_in_present=False, quality_in=0,
                    quality_out_present=False, quality_out=0, flags=0,
                    owner_count=0, prior_balance=100_000_000,
                    dst_exists=True, self_dst=False,
                    fix_trust_lines_to_self=True, **create_kw):
    # SetTrust.cpp:365-449, 696-746 (no existing line)
    if not fix_trust_lines_to_self and self_dst:  # 431-440
        return {"result": trust_delete(), "deleted_self_line": True}
    if not dst_exists:  # 442-449
        return {"result": "tecNO_DST"}
    u_quality_in = quality_in if quality_in_present else 0  # 408
    u_quality_out = quality_out if quality_out_present else 0  # 409-410
    if quality_out_present and u_quality_out == QUALITY_ONE:  # 412-413
        u_quality_out = 0
    b_set_auth = bool(flags & TF_SETF_AUTH)
    if limit == 0 and (not quality_in_present or not u_quality_in) and \
            (not quality_out_present or not u_quality_out) and \
            not b_set_auth:  # 697-708; freeze/no-ripple flags ignored
        return {"result": "tecNO_LINE_REDUNDANT"}
    if prior_balance < reserve_create(owner_count):  # 709-718
        return {"result": "tecNO_LINE_INSUF_RESERVE"}
    return trust_create(
        b_auth=b_set_auth,
        b_no_ripple=bool(flags & TF_SET_NO_RIPPLE) and
        not flags & TF_CLEAR_NO_RIPPLE,  # 738
        b_freeze=bool(flags & TF_SET_FREEZE) and
        not flags & TF_CLEAR_FREEZE,  # 739
        b_deep_freeze=bool(flags & TF_SET_DEEP_FREEZE),  # 740, raw
        limit=limit, quality_in=u_quality_in,
        quality_out=u_quality_out, balance=0, **create_kw)

def do_apply_existing(b_high=False, low_balance=0, low_limit=0,
                      high_limit=0, new_limit=100,
                      quality_in_present=False, quality_in=0,
                      quality_out_present=False, quality_out=0,
                      stored_low_qin=0, stored_high_qin=0,
                      stored_low_qout=0, stored_high_qout=0,
                      flags_in=0, flags=0, no_freeze=False,
                      low_default_ripple=False,
                      high_default_ripple=False, fix1578=True,
                      owner_count=0, prior_balance=100_000_000,
                      bad_currency=False, dst_exists=True):
    # SetTrust.cpp:442-695 (existing line)
    if not dst_exists:  # 442-449
        return {"result": "tecNO_DST"}
    u_quality_in = quality_in if quality_in_present else 0
    u_quality_out = quality_out if quality_out_present else 0
    if quality_out_present and u_quality_out == QUALITY_ONE:
        u_quality_out = 0  # 412-413
    high_balance = -low_balance  # 476-477
    # Own limit overwritten, issuer rewritten to account (451-489)
    if b_high:
        high_limit = new_limit
    else:
        low_limit = new_limit
    stored = {"sfLowQualityIn": stored_low_qin,
              "sfHighQualityIn": stored_high_qin,
              "sfLowQualityOut": stored_low_qout,
              "sfHighQualityOut": stored_high_qout}
    def quality_side(present, value, low_key, high_key):
        # 495-527 / 539-571: absent retains, non-zero sets,
        # zero clears the field
        if not present:
            return stored[low_key], stored[high_key]
        if value:
            stored[high_key if b_high else low_key] = value
        else:
            stored[high_key if b_high else low_key] = 0
        return stored[low_key], stored[high_key]
    u_low_qin, u_high_qin = quality_side(
        quality_in_present, u_quality_in,
        "sfLowQualityIn", "sfHighQualityIn")
    if u_low_qin == QUALITY_ONE:
        u_low_qin = 0  # 529-530, local only
    if u_high_qin == QUALITY_ONE:
        u_high_qin = 0  # 532-533
    u_low_qout, u_high_qout = quality_side(
        quality_out_present, u_quality_out,
        "sfLowQualityOut", "sfHighQualityOut")
    if u_low_qout == QUALITY_ONE:
        u_low_qout = 0  # 601-602
    if u_high_qout == QUALITY_ONE:
        u_high_qout = 0  # 604-605
    u_flags_out = flags_in
    b_set_no_ripple = bool(flags & TF_SET_NO_RIPPLE)
    b_clear_no_ripple = bool(flags & TF_CLEAR_NO_RIPPLE)
    if b_set_no_ripple and not b_clear_no_ripple:  # 576-584
        own_balance = high_balance if b_high else low_balance
        if own_balance >= 0:
            u_flags_out |= (LSF_HIGH_NO_RIPPLE if b_high
                            else LSF_LOW_NO_RIPPLE)
        elif fix1578:
            return {"result": "tecNO_PERMISSION"}
    elif b_clear_no_ripple and not b_set_no_ripple:  # 585-588
        u_flags_out &= ~(LSF_HIGH_NO_RIPPLE if b_high
                         else LSF_LOW_NO_RIPPLE)
    u_flags_out = compute_freeze_flags(  # 590-599
        u_flags_out, b_high, no_freeze,
        bool(flags & TF_SET_FREEZE), bool(flags & TF_CLEAR_FREEZE),
        bool(flags & TF_SET_DEEP_FREEZE),
        bool(flags & TF_CLEAR_DEEP_FREEZE))
    # Reserve-set predicates 607-627
    low_reserve_set = bool(
        u_low_qin or u_low_qout or
        ((u_flags_out & LSF_LOW_NO_RIPPLE) == 0) != low_default_ripple or
        (u_flags_out & LSF_LOW_FREEZE) or low_limit or
        low_balance > 0)
    high_reserve_set = bool(
        u_high_qin or u_high_qout or
        ((u_flags_out & LSF_HIGH_NO_RIPPLE) == 0) !=
        high_default_ripple or
        (u_flags_out & LSF_HIGH_FREEZE) or high_limit or
        high_balance > 0)
    b_default = not low_reserve_set and not high_reserve_set
    low_reserved = bool(flags_in & LSF_LOW_RESERVE)
    high_reserved = bool(flags_in & LSF_HIGH_RESERVE)
    if flags & TF_SETF_AUTH:  # 630-633, after reserve predicates
        u_flags_out |= LSF_HIGH_AUTH if b_high else LSF_LOW_AUTH
    owner_delta_low = owner_delta_high = 0
    reserve_increase = False
    if low_reserve_set and not low_reserved:  # 635-643
        owner_delta_low += 1
        u_flags_out |= LSF_LOW_RESERVE
        if not b_high:
            reserve_increase = True
    if not low_reserve_set and low_reserved:  # 645-650
        owner_delta_low -= 1
        u_flags_out &= ~LSF_LOW_RESERVE
    if high_reserve_set and not high_reserved:  # 652-660
        owner_delta_high += 1
        u_flags_out |= LSF_HIGH_RESERVE
        if b_high:
            reserve_increase = True
    if not high_reserve_set and high_reserved:  # 662-667
        owner_delta_high -= 1
        u_flags_out &= ~LSF_HIGH_RESERVE
    out = {"sfFlags": u_flags_out, "sfLowLimit": low_limit,
           "sfHighLimit": high_limit, "sfBalance": low_balance,
           "high_balance": high_balance, "stored": stored,
           "owner_delta_low": owner_delta_low,
           "owner_delta_high": owner_delta_high,
           "reserve_increase": reserve_increase,
           "default": b_default}
    if b_default or bad_currency:  # 672-678
        out["result"] = trust_delete()
        out["deleted"] = True
    elif reserve_increase and \
            prior_balance < reserve_create(owner_count):  # 680-688
        out["result"] = "tecINSUF_RESERVE_LINE"
    else:  # 689-694
        out["result"] = "tesSUCCESS"
        out["updated"] = True
    return out

CASES = []
def case(name):
    def deco(fn):
        CASES.append((name, fn)); return fn
    return deco

# A1 format / flags / gate / object / keylet
@case("tx_format_type20_delegatable_optional_fields")
def _(): return TX_TYPE == 20
@case("flags_mask_allows_trustset_flags_rejects_others")
def _():
    ok = TF_SETF_AUTH | TF_SET_NO_RIPPLE | TF_CLEAR_NO_RIPPLE | \
        TF_SET_FREEZE | TF_CLEAR_FREEZE | TF_SET_DEEP_FREEZE | \
        TF_CLEAR_DEEP_FREEZE | TF_UNIVERSAL
    return preflight(flags=ok) == "tesSUCCESS" and \
        preflight(flags=0x00080000) == "temINVALID_FLAG"
@case("no_tx_feature_gate_no_extra_features")
def _(): return preflight() == "tesSUCCESS"  # uint256{} + base true
@case("deepfreeze_flags_gated_in_preflight")
def _():
    return preflight(flags=TF_SET_DEEP_FREEZE,
                     deep_freeze_feature=False) == "temINVALID_FLAG" \
        and preflight(flags=TF_CLEAR_DEEP_FREEZE,
                      deep_freeze_feature=False) == "temINVALID_FLAG" \
        and preflight(flags=TF_SET_DEEP_FREEZE,
                      deep_freeze_feature=True) == "tesSUCCESS"
@case("ltripplestate_object_fields")
def _():
    return LT_RIPPLE_STATE == 0x0072 and len(LINE_FIELDS) == 11 and \
        "sfLowLimit" in LINE_FIELDS and "sfHighQualityOut" in LINE_FIELDS
@case("line_keylet_canonical_minmax_order")
def _():
    # Indexes.cpp:246-273: minmax(id0, id1) hashed with currency
    def key(a, b, ccy):
        lo, hi = min(a, b), max(a, b)
        return (LT_RIPPLE_STATE, lo, hi, ccy)
    return key("alice", "bob", "USD") == key("bob", "alice", "USD") \
        and key("alice", "bob", "USD") != key("alice", "bob", "EUR")
# A3 preflight limit amount
@case("preflight_illegal_net_bad_amount")
def _(): return preflight(legal_net=False, native=True) == "temBAD_AMOUNT"
@case("preflight_native_limit_bad_limit")
def _(): return preflight(native=True) == "temBAD_LIMIT"
@case("preflight_bad_currency_sentinel")
def _(): return preflight(bad_currency=True) == "temBAD_CURRENCY"
@case("preflight_negative_limit_bad_limit")
def _(): return preflight(limit=-1) == "temBAD_LIMIT"
@case("preflight_zero_and_positive_limit_ok")
def _():
    return preflight(limit=0) == "tesSUCCESS" and \
        preflight(limit=100) == "tesSUCCESS"
@case("preflight_no_issuer_dst_needed")
def _(): return preflight(issuer_present=False) == "temDST_NEEDED"
# A4 delegate permission
@case("permission_no_delegate_object")
def _():
    return check_permission(delegate=True, delegate_exists=False) == \
        "tecNO_DELEGATE_PERMISSION"
@case("permission_no_delegate_and_general_grant_ok")
def _():
    return check_permission() == "tesSUCCESS" and \
        check_permission(delegate=True, general_grant=True,
                         flags=TF_SET_NO_RIPPLE) == "tesSUCCESS"
@case("permission_granular_other_flag_or_quality_rejected")
def _():
    return check_permission(delegate=True, flags=TF_SET_NO_RIPPLE) == \
        "tecNO_DELEGATE_PERMISSION" and \
        check_permission(delegate=True, quality_in_present=True) == \
        "tecNO_DELEGATE_PERMISSION" and \
        check_permission(delegate=True, flags=TF_SET_DEEP_FREEZE) == \
        "tecNO_DELEGATE_PERMISSION"
@case("permission_granular_cannot_create_line")
def _():
    return check_permission(delegate=True, line_exists=False,
                            flags=TF_SETF_AUTH,
                            granular=("TrustlineAuthorize",)) == \
        "tecNO_DELEGATE_PERMISSION"
@case("permission_granular_missing_permission_rejected")
def _():
    return check_permission(delegate=True, flags=TF_SETF_AUTH) == \
        "tecNO_DELEGATE_PERMISSION" and \
        check_permission(delegate=True, flags=TF_SET_FREEZE,
                         granular=("TrustlineAuthorize",)) == \
        "tecNO_DELEGATE_PERMISSION" and \
        check_permission(delegate=True, flags=TF_CLEAR_FREEZE,
                         granular=("TrustlineFreeze",)) == \
        "tecNO_DELEGATE_PERMISSION"
@case("permission_granular_limit_unchanged_only")
def _():
    return check_permission(delegate=True, flags=TF_SET_FREEZE,
                            granular=("TrustlineFreeze",),
                            cur_limit=100, new_limit=100) == "tesSUCCESS" \
        and check_permission(delegate=True, flags=TF_SET_FREEZE,
                             granular=("TrustlineFreeze",),
                             cur_limit=100, new_limit=200) == \
        "tecNO_DELEGATE_PERMISSION"
# A4 preclaim
@case("preclaim_no_account_ter_no_account")
def _(): return preclaim(account_exists=False) == "terNO_ACCOUNT"
@case("preclaim_setauth_requires_requireauth")
def _():
    return preclaim(flags=TF_SETF_AUTH, require_auth=False) == \
        "tefNO_AUTH_REQUIRED" and \
        preclaim(flags=TF_SETF_AUTH, require_auth=True) == "tesSUCCESS"
@case("preclaim_self_fix_enabled_dst_is_src")
def _():
    return preclaim(self_dst=True, line_exists=True) == "temDST_IS_SRC"
@case("preclaim_self_fix_disabled_existing_line_passes")
def _():
    return preclaim(self_dst=True, fix_trust_lines_to_self=False,
                    line_exists=False) == "temDST_IS_SRC" and \
        preclaim(self_dst=True, fix_trust_lines_to_self=False,
                 line_exists=True) == "tesSUCCESS"
@case("preclaim_missing_dst_gated_vs_ungated")
def _():
    return preclaim(dst_exists=False,
                    disallow_incoming_feature=True) == "tecNO_DST" and \
        preclaim(dst_exists=False, amm_enabled=True) == "tecNO_DST" and \
        preclaim(dst_exists=False, single_asset_vault=True) == \
        "tecNO_DST" and \
        preclaim(dst_exists=False) == "tesSUCCESS"
@case("preclaim_disallow_incoming_trustline")
def _():
    kw = dict(disallow_incoming_feature=True,
              disallow_incoming_flag=True)
    return preclaim(**kw) == "tecNO_PERMISSION" and \
        preclaim(line_exists=True, fix_disallow_incoming_v1=True,
                 **kw) == "tesSUCCESS" and \
        preclaim(line_exists=True, **kw) == "tecNO_PERMISSION"
@case("preclaim_amm_pseudo_existing_or_lp_token_ok")
def _():
    return preclaim(dst_pseudo="amm", line_exists=True,
                    lp_balance=0) == "tesSUCCESS" and \
        preclaim(dst_pseudo="amm", lp_balance=10,
                 lp_currency_matches=True) == "tesSUCCESS" and \
        preclaim(dst_pseudo="amm", amm_exists=False) == "tecINTERNAL"
@case("preclaim_amm_pseudo_empty")
def _():
    return preclaim(dst_pseudo="amm", lp_balance=0) == "tecAMM_EMPTY"
@case("preclaim_amm_pseudo_wrong_currency")
def _():
    return preclaim(dst_pseudo="amm", lp_balance=10,
                    lp_currency_matches=False) == "tecNO_PERMISSION"
@case("preclaim_vault_loanbroker_pseudo_existing_only")
def _():
    return preclaim(dst_pseudo="vault") == "tecNO_PERMISSION" and \
        preclaim(dst_pseudo="loan_broker") == "tecNO_PERMISSION" and \
        preclaim(dst_pseudo="vault", line_exists=True) == "tesSUCCESS"
@case("preclaim_other_pseudo_account")
def _(): return preclaim(dst_pseudo="other") == "tecPSEUDO_ACCOUNT"
@case("preclaim_deepfreeze_nofreeze_no_permission")
def _():
    return preclaim(no_freeze=True, flags=TF_SET_FREEZE) == \
        "tecNO_PERMISSION" and \
        preclaim(no_freeze=True, flags=TF_SET_DEEP_FREEZE) == \
        "tecNO_PERMISSION" and \
        preclaim(no_freeze=True, flags=TF_CLEAR_FREEZE,
                 line_exists=True, line_flags=LSF_LOW_FREEZE) == \
        "tesSUCCESS"
@case("preclaim_deepfreeze_set_clear_conflict")
def _():
    return preclaim(flags=TF_SET_FREEZE | TF_CLEAR_DEEP_FREEZE) == \
        "tecNO_PERMISSION" and \
        preclaim(flags=TF_SET_DEEP_FREEZE | TF_CLEAR_FREEZE) == \
        "tecNO_PERMISSION"
@case("preclaim_deepfreeze_requires_freeze")
def _():
    return preclaim(flags=TF_SET_DEEP_FREEZE) == "tecNO_PERMISSION" \
        and preclaim(flags=TF_CLEAR_FREEZE, line_exists=True,
                     line_flags=LSF_LOW_FREEZE | LSF_LOW_DEEP_FREEZE) \
        == "tecNO_PERMISSION"
@case("preclaim_deepfreeze_on_frozen_ok")
def _():
    return preclaim(flags=TF_SET_DEEP_FREEZE, line_exists=True,
                    line_flags=LSF_LOW_FREEZE) == "tesSUCCESS" and \
        preclaim(flags=TF_SET_FREEZE | TF_SET_DEEP_FREEZE) == \
        "tesSUCCESS" and \
        preclaim(flags=TF_CLEAR_FREEZE | TF_CLEAR_DEEP_FREEZE,
                 line_exists=True,
                 line_flags=LSF_LOW_FREEZE | LSF_LOW_DEEP_FREEZE) == \
        "tesSUCCESS"
# A5 apply: create path
@case("apply_missing_dst_tec_no_dst")
def _():
    return do_apply_create(dst_exists=False)["result"] == "tecNO_DST" \
        and do_apply_existing(dst_exists=False)["result"] == "tecNO_DST"
@case("apply_self_legacy_line_deleted")
def _():
    d = do_apply_create(self_dst=True, fix_trust_lines_to_self=False)
    return d["result"] == "tesSUCCESS" and d["deleted_self_line"]
@case("apply_create_new_line_low_side")
def _():
    d = do_apply_create(limit=100, quality_in_present=True,
                        quality_in=500, quality_out_present=True,
                        quality_out=QUALITY_ONE)
    line = d["line"]
    return d["result"] == "tesSUCCESS" and line["sfLowLimit"] == 100 \
        and line["sfHighLimit"] == 0 and line["sfBalance"] == 0 \
        and line["sfFlags"] & LSF_LOW_RESERVE \
        and not line["sfFlags"] & LSF_HIGH_RESERVE \
        and line["sfLowQualityIn"] == 500 \
        and "sfLowQualityOut" not in line \
        and d["owner_delta_creator"] == 1 and d["owner_delta_peer"] == 0
@case("apply_create_high_side_peer_default_ripple")
def _():
    d = do_apply_create(
        limit=100, flags=TF_SETF_AUTH | TF_SET_NO_RIPPLE |
        TF_SET_FREEZE | TF_SET_DEEP_FREEZE, b_high=True,
        peer_default_ripple=False)
    f = d["line"]["sfFlags"]
    return d["line"]["sfHighLimit"] == 100 and \
        d["line"]["sfLowLimit"] == 0 and f & LSF_HIGH_RESERVE and \
        f & LSF_HIGH_AUTH and f & LSF_HIGH_NO_RIPPLE and \
        f & LSF_HIGH_FREEZE and f & LSF_HIGH_DEEP_FREEZE and \
        f & LSF_LOW_NO_RIPPLE  # peer without DefaultRipple
@case("apply_create_redundant_defaults")
def _():
    return do_apply_create(limit=0)["result"] == \
        "tecNO_LINE_REDUNDANT" and \
        do_apply_create(limit=0, flags=TF_SET_FREEZE)["result"] == \
        "tecNO_LINE_REDUNDANT" and \
        do_apply_create(limit=0, flags=TF_SETF_AUTH)["result"] == \
        "tesSUCCESS" and \
        do_apply_create(limit=0, quality_in_present=True,
                        quality_in=5)["result"] == "tesSUCCESS"
@case("apply_create_reserve_owner_count_gate")
def _():
    return reserve_create(0) == 0 and reserve_create(1) == 0 and \
        reserve_create(2) == 10_000_000 + 3 * 2_000_000 and \
        do_apply_create(owner_count=2,
                        prior_balance=reserve_create(2) - 1)["result"] \
        == "tecNO_LINE_INSUF_RESERVE" and \
        do_apply_create(owner_count=1, prior_balance=0)["result"] \
        == "tesSUCCESS"
@case("apply_create_trustcreate_failures")
def _():
    return do_apply_create(low_dir_full=True)["result"] == \
        "tecDIR_FULL" and \
        do_apply_create(peer_exists=False)["result"] == "tecNO_TARGET"
# A5 apply: existing line
@case("apply_existing_update_limit_and_quality")
def _():
    d = do_apply_existing(new_limit=250, quality_in_present=True,
                          quality_in=QUALITY_ONE,
                          quality_out_present=True, quality_out=700,
                          stored_low_qout=900)
    e = do_apply_existing(new_limit=250, quality_out_present=True,
                          quality_out=0, stored_low_qout=900,
                          stored_low_qin=300)
    f = do_apply_existing(new_limit=250, stored_low_qin=300)
    return d["result"] == "tesSUCCESS" and d["sfLowLimit"] == 250 \
        and d["stored"]["sfLowQualityIn"] == QUALITY_ONE \
        and d["stored"]["sfLowQualityOut"] == 700 \
        and e["stored"]["sfLowQualityOut"] == 0 \
        and e["stored"]["sfLowQualityIn"] == 300 \
        and f["stored"]["sfLowQualityIn"] == 300
@case("apply_existing_noripple_set_clear")
def _():
    d = do_apply_existing(flags=TF_SET_NO_RIPPLE)
    e = do_apply_existing(flags=TF_CLEAR_NO_RIPPLE,
                          flags_in=LSF_LOW_NO_RIPPLE | LSF_LOW_RESERVE)
    g = do_apply_existing(flags=TF_SET_NO_RIPPLE | TF_CLEAR_NO_RIPPLE)
    return d["sfFlags"] & LSF_LOW_NO_RIPPLE and \
        not e["sfFlags"] & LSF_LOW_NO_RIPPLE and \
        not g["sfFlags"] & LSF_LOW_NO_RIPPLE
@case("apply_existing_noripple_negative_balance_fix1578")
def _():
    return do_apply_existing(low_balance=-5, flags=TF_SET_NO_RIPPLE,
                             fix1578=True)["result"] == \
        "tecNO_PERMISSION" and \
        do_apply_existing(low_balance=-5, flags=TF_SET_NO_RIPPLE,
                          fix1578=False)["result"] == "tesSUCCESS"
@case("apply_existing_freeze_auth_flags")
def _():
    d = do_apply_existing(b_high=True, new_limit=100,
                          flags=TF_SETF_AUTH | TF_SET_FREEZE |
                          TF_SET_DEEP_FREEZE)
    e = do_apply_existing(flags=TF_CLEAR_FREEZE | TF_CLEAR_DEEP_FREEZE,
                          flags_in=LSF_LOW_FREEZE | LSF_LOW_DEEP_FREEZE)
    f = compute_freeze_flags(0, False, True, True, False, True, False)
    return d["sfFlags"] & LSF_HIGH_AUTH and \
        d["sfFlags"] & LSF_HIGH_FREEZE and \
        d["sfFlags"] & LSF_HIGH_DEEP_FREEZE and \
        not e["sfFlags"] & (LSF_LOW_FREEZE | LSF_LOW_DEEP_FREEZE) and \
        f == 0  # NoFreeze blocks setting either freeze flag
@case("apply_existing_reserve_set_owner_increase")
def _():
    d = do_apply_existing(new_limit=100)  # limit makes low reserve set
    e = do_apply_existing(new_limit=0, high_limit=100, b_high=False,
                          low_balance=5)
    return d["owner_delta_low"] == 1 and \
        d["sfFlags"] & LSF_LOW_RESERVE and d["reserve_increase"] and \
        e["owner_delta_low"] == 1 and e["owner_delta_high"] == 1
@case("apply_existing_default_line_deleted_owner_decrease")
def _():
    # Both accounts DefaultRipple, so absent NoRipple flags are the
    # default state and neither side's reserve predicate fires.
    d = do_apply_existing(new_limit=0, low_default_ripple=True,
                          high_default_ripple=True,
                          flags_in=LSF_LOW_RESERVE | LSF_HIGH_RESERVE)
    return d["result"] == "tesSUCCESS" and d["deleted"] and \
        d["default"] and d["owner_delta_low"] == -1 and \
        d["owner_delta_high"] == -1
@case("apply_existing_reserve_increase_insuf_reserve")
def _():
    d = do_apply_existing(new_limit=100, owner_count=2,
                          prior_balance=reserve_create(2) - 1)
    e = do_apply_existing(new_limit=100, owner_count=2,
                          prior_balance=reserve_create(2))
    return d["result"] == "tecINSUF_RESERVE_LINE" and \
        e["result"] == "tesSUCCESS"
@case("apply_existing_bad_currency_line_deleted")
def _():
    d = do_apply_existing(new_limit=100, bad_currency=True)
    return d["deleted"] and d["result"] == "tesSUCCESS"
@case("apply_existing_balance_sign_and_limit_side")
def _():
    d = do_apply_existing(b_high=True, low_balance=40, low_limit=111,
                          high_limit=222, new_limit=333)
    return d["sfBalance"] == 40 and d["high_balance"] == -40 and \
        d["sfLowLimit"] == 111 and d["sfHighLimit"] == 333
@case("apply_trustdelete_dir_remove_failure")
def _():
    return trust_delete(low_dir_remove_ok=False) == "tefBAD_LEDGER" \
        and trust_delete(high_dir_remove_ok=False) == "tefBAD_LEDGER" \
        and trust_delete() == "tesSUCCESS"

def main():
    results = []
    for name, fn in CASES:
        try:
            ok = bool(fn()); detail = "ok" if ok else "assertion false"
        except Exception as exc:
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        results.append({"case": name, "pass": ok, "detail": detail})
    payload = {"pin": PIN, "cases": results,
               "passed": sum(r["pass"] for r in results),
               "total": len(results),
               "overall_pass": all(r["pass"] for r in results)}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    payload["digest"] = hashlib.sha256(canonical.encode()).hexdigest()
    print(json.dumps(payload, indent=2, sort_keys=True))
    print(f"HARNESS {'PASS' if payload['overall_pass'] else 'FAIL'}: "
          f"{payload['passed']}/{payload['total']} cases passed",
          file=sys.stderr)
    print(f"digest: {payload['digest']}", file=sys.stderr)
    return 0 if payload["overall_pass"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
