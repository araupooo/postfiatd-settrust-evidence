# Claim index — SetTrust (TrustSet)

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`, ledger `src/libxrpl/ledger/`.
SetTrust.cpp/.h and Transactor.cpp/.h are transactor-detail
files unless pathed.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| ttTRUST_SET=20 delegatable, LimitAmount/QualityIn/QualityOut optional (A1) | transactions.macro:305-313; tx_format_type20_delegatable_optional_fields | format | verified |
| Flag mask allows TrustSet flags, rejects others (A1) | SetTrust.cpp:70-74; TxFlags.h:115-124; Transactor.cpp:87-93; flags_mask_allows_trustset_flags_rejects_others | temINVALID_FLAG | verified |
| No tx feature, no checkExtraFeatures override (A1) | transactions.macro:308; SetTrust.h:29-54; Transactor.h:376-379,412-431; no_tx_feature_gate_no_extra_features | tesSUCCESS | verified |
| Deep-freeze flags invalid without featureDeepFreeze (A3) | SetTrust.cpp:84-92; features.macro:58; deepfreeze_flags_gated_in_preflight | temINVALID_FLAG | verified |
| ltRIPPLE_STATE fields (A2) | ledger_entries.macro:295-307; ltripplestate_object_fields | object | verified |
| Line keylet canonical min/max order (A2) | Indexes.cpp:246-273; line_keylet_canonical_minmax_order | keylet | verified |
| Illegal native amount (A3) | SetTrust.cpp:96-97; STAmount.h:633-636; preflight_illegal_net_bad_amount | temBAD_AMOUNT | verified |
| Native limit (A3) | SetTrust.cpp:99-104; preflight_native_limit_bad_limit | temBAD_LIMIT | verified |
| Bad-currency sentinel limit (A3) | SetTrust.cpp:106-110; preflight_bad_currency_sentinel | temBAD_CURRENCY | verified |
| Negative limit (A3) | SetTrust.cpp:112-116; preflight_negative_limit_bad_limit | temBAD_LIMIT | verified |
| Zero and positive limit pass (A3) | SetTrust.cpp:112-127; preflight_zero_and_positive_limit_ok | tesSUCCESS | verified |
| Missing issuer (A3) | SetTrust.cpp:118-125; preflight_no_issuer_dst_needed | temDST_NEEDED | verified |
| Delegate without delegate object (A4) | SetTrust.cpp:137-141; permission_no_delegate_object | tecNO_DELEGATE_PERMISSION | verified |
| No delegate / general grant pass (A4) | SetTrust.cpp:133-144; permission_no_delegate_and_general_grant_ok | tesSUCCESS | verified |
| Granular: other flag or quality field (A4) | SetTrust.cpp:146-155; TxFlags.h:125; permission_granular_other_flag_or_quality_rejected | tecNO_DELEGATE_PERMISSION | verified |
| Granular cannot create line (A4) | SetTrust.cpp:158-164; permission_granular_cannot_create_line | tecNO_DELEGATE_PERMISSION | verified |
| Granular missing permission per flag (A4) | SetTrust.cpp:166-176; permission_granular_missing_permission_rejected | tecNO_DELEGATE_PERMISSION | verified |
| Granular limit must be unchanged (A4) | SetTrust.cpp:178-190; permission_granular_limit_unchanged_only | tesSUCCESS / tecNO_DELEGATE_PERMISSION | verified |
| Missing sender account (A4) | SetTrust.cpp:196-200; preclaim_no_account_ter_no_account | terNO_ACCOUNT | verified |
| tfSetfAuth requires lsfRequireAuth (A4) | SetTrust.cpp:202-210; preclaim_setauth_requires_requireauth | tefNO_AUTH_REQUIRED | verified |
| Self line, fixTrustLinesToSelf on (A4) | SetTrust.cpp:217-221; preclaim_self_fix_enabled_dst_is_src | temDST_IS_SRC | verified |
| Self line, fix off, existing passes (A4) | SetTrust.cpp:222-239; preclaim_self_fix_disabled_existing_line_passes | temDST_IS_SRC / tesSUCCESS | verified |
| Missing destination gated vs ungated (A4) | SetTrust.cpp:241-247; AMMCore.cpp:128-132; preclaim_missing_dst_gated_vs_ungated | tecNO_DST / tesSUCCESS | verified |
| DisallowIncomingTrustline, V1 existing-line pass (A4) | SetTrust.cpp:249-268; preclaim_disallow_incoming_trustline | tecNO_PERMISSION / tesSUCCESS | verified |
| AMM pseudo existing line or LP currency (A4) | SetTrust.cpp:278-297; preclaim_amm_pseudo_existing_or_lp_token_ok | tesSUCCESS / tecINTERNAL | verified |
| AMM pseudo empty pool (A4) | SetTrust.cpp:288-291; preclaim_amm_pseudo_empty | tecAMM_EMPTY | verified |
| AMM pseudo wrong currency (A4) | SetTrust.cpp:292-293; preclaim_amm_pseudo_wrong_currency | tecNO_PERMISSION | verified |
| Vault/loan-broker pseudo existing line only (A4) | SetTrust.cpp:298-305; preclaim_vault_loanbroker_pseudo_existing_only | tecNO_PERMISSION / tesSUCCESS | verified |
| Other pseudo-account destination (A4) | SetTrust.cpp:306-307; preclaim_other_pseudo_account | tecPSEUDO_ACCOUNT | verified |
| NoFreeze blocks setting freeze/deep freeze (A4) | SetTrust.cpp:313-321; preclaim_deepfreeze_nofreeze_no_permission | tecNO_PERMISSION | verified |
| Set and clear freeze in one tx (A4) | SetTrust.cpp:323-331; preclaim_deepfreeze_set_clear_conflict | tecNO_PERMISSION | verified |
| Deep freeze requires freeze end state (A4) | SetTrust.cpp:333-359; computeFreezeFlags 34-64; preclaim_deepfreeze_requires_freeze | tecNO_PERMISSION | verified |
| Deep freeze on frozen / set both / clear both (A4) | SetTrust.cpp:349-362; preclaim_deepfreeze_on_frozen_ok | tesSUCCESS | verified |
| Missing destination in doApply (A5) | SetTrust.cpp:442-449; apply_missing_dst_tec_no_dst | tecNO_DST | verified |
| Legacy self line deleted in doApply (A5) | SetTrust.cpp:427-440; apply_self_legacy_line_deleted | tesSUCCESS | verified |
| Create line low side, quality-out QUALITY_ONE dropped (A5) | SetTrust.cpp:408-413,719-746; View.cpp:1658-1782; apply_create_new_line_low_side | tesSUCCESS | verified |
| Create line high side, peer DefaultRipple absent (A5) | View.cpp:1746-1772; apply_create_high_side_peer_default_ripple | flags | verified |
| Redundant default creation (A5) | SetTrust.cpp:696-708; apply_create_redundant_defaults | tecNO_LINE_REDUNDANT | verified |
| Creation reserve, owner count below two free (A5) | SetTrust.cpp:384-406,709-718; Fees.h:49-52; apply_create_reserve_owner_count_gate | tecNO_LINE_INSUF_RESERVE | verified |
| trustCreate dir-full / missing peer (A5) | View.cpp:1695-1709,1723-1725; apply_create_trustcreate_failures | tecDIR_FULL / tecNO_TARGET | verified |
| Existing limit/quality set, clear, retain (A5) | SetTrust.cpp:483-571; apply_existing_update_limit_and_quality | fields | verified |
| No-ripple set/clear/both (A5) | SetTrust.cpp:576-588; apply_existing_noripple_set_clear | flag | verified |
| No-ripple negative balance under fix1578 (A5) | SetTrust.cpp:578-584; features.macro:116; apply_existing_noripple_negative_balance_fix1578 | tecNO_PERMISSION | verified |
| Freeze/deep-freeze/auth flags, NoFreeze block (A5) | SetTrust.cpp:590-599,630-633; computeFreezeFlags 34-64; apply_existing_freeze_auth_flags | flags | verified |
| Reserve set raises owner count both sides (A5) | SetTrust.cpp:607-660; apply_existing_reserve_set_owner_increase | owner +1 | verified |
| Default line deleted, owner counts drop (A5) | SetTrust.cpp:623-678; View.cpp:1885-1923; apply_existing_default_line_deleted_owner_decrease | deleted | verified |
| Own reserve increase without balance (A5) | SetTrust.cpp:679-688; apply_existing_reserve_increase_insuf_reserve | tecINSUF_RESERVE_LINE | verified |
| Bad-currency existing line deleted (A5) | SetTrust.cpp:672-678; apply_existing_bad_currency_line_deleted | deleted | verified |
| Balance sign and limit side (A5) | SetTrust.cpp:467-489; apply_existing_balance_sign_and_limit_side | fields | verified |
| trustDelete directory failure (A5) | View.cpp:1899-1922; apply_trustdelete_dir_remove_failure | tefBAD_LEDGER | verified |
