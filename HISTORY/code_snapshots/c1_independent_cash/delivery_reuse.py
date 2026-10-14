"""Exact historical detailed-wallet reuse, including a voluntary internal cap.

External permission labels can differ only when the actual submission budget,
targets, execution policy, fee, opening state and complete source identity match.
No observed daily-order maximum is used as an equivalence shortcut.
"""
import shutil
import research_cash as r
import reuse_extension

INDEX={}


def wallet_key(fp):
    cfg=fp['config']
    return r.digest(dict(input_fingerprint=fp['input_fingerprint'],
        extensions=fp['extension_code_hashes'],
        actual_policy=reuse_extension.key(cfg,fp['target_sha256'],fp['max_orders']),
        actual_fee=fp['fee'],start=fp['start'],stop=fp['stop'],opening_state_sha256=fp['state_sha256']))


def register(fp,folder):
    INDEX[wallet_key(fp)]=(folder,r.sha(folder/'delivery_fingerprint.json'))


def equivalent_alias(old,new,folder):
    if wallet_key(old)!=wallet_key(new):return False
    r.put(folder/'EXACT_CONFIG_ALIAS.json',dict(previous_fingerprint=old,
        current_fingerprint=new,actual_wallet_key=wallet_key(new),
        reason='Identical target, actual policy/internalbudget, fee, window, openingstate and source identity'))
    r.put(folder/'delivery_fingerprint.json',new)
    register(new,folder)
    return True


def copy_exact(fp,folder):
    source=INDEX.get(wallet_key(fp))
    if source is None:return False
    source,source_fp_sha=source
    assert source.resolve().is_relative_to(r.OUT.resolve())
    assert folder.resolve().is_relative_to(r.OUT.resolve())
    assert r.sha(source/'delivery_fingerprint.json')==source_fp_sha
    assert source!=folder and not folder.exists()
    folder.parent.mkdir(parents=True,exist_ok=True)
    shutil.copytree(source,folder)
    r.put(folder/'REUSED_EXACT_WALLET.json',dict(source_path=str(source.relative_to(r.OUT)),
        source_delivery_fingerprint_sha256=source_fp_sha,actual_wallet_key=wallet_key(fp),
        proof='Exact targets/actualbudget/policy/fee/startstop/openingstate/source;not merely a nonbinding observed maximum'))
    r.put(folder/'delivery_fingerprint.json',fp)
    register(fp,folder)
    return True
