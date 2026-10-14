"""Save final delivery evidence without rerunning research or changing its freeze."""
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
BASE = OUT.parent

def read(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

freeze = read("FREEZE70.json")
for rel, expected in freeze["code_hashes"].items():
    assert digest(BASE / rel) == expected, rel
assert read("VERIFIED70.json")["accounting_passed"] is True
assert read("REPRODUCTION_CHECK70.json")["exact_ledger_and_metric_match"] is True
assert read("SEARCH_DELIVERY_CHECK.json")["failed_trials"] == 0
assert "最終獨立方法審查" in (OUT / "METHOD_REVIEW.md").read_text(encoding="utf-8")
with (OUT / "history/kpi_comparison.csv").open(encoding="utf-8", newline="") as f:
    historical = {r["candidate"]: float(r["asset_multiple"]) for r in csv.DictReader(f)}
with (OUT / "combined_observation/kpi_comparison.csv").open(encoding="utf-8", newline="") as f:
    extended = {r["candidate"]: float(r["asset_multiple"]) for r in csv.DictReader(f) if float(r["cost_bps"]) == 10}
assert historical["Candidate1"] < 70 < extended["Candidate1"]
stamp = datetime.now(timezone.utc).isoformat()
tests = {
    "recorded_at_utc": stamp,
    "evidence": "Completed test command outputs in this research session; no extra test rerun for this record",
    "original_tests_passed": 38,
    "new_tests_passed": 23,
    "total_passed": 61,
    "failures": 0,
    "root_ledger_sets_passed": 36,
    "independent_historical_ledger_sets_passed": 57,
    "reproduction_check": "REPRODUCTION_CHECK70.json",
    "independent_method_review": "METHOD_REVIEW.md",
    "does_not_certify_initial_publication_vintages_or_live_execution": True,
}
(OUT / "TEST_RESULTS70.json").write_text(json.dumps(tests, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
checkpoint = """# 70倍重算最終接續紀錄

本次重算與交付驗證已停止修改，保留全部試驗與交付。原2017–2025目標未達，不把延伸期間結果替代原期限，也不聲稱70倍不可能。

每邊10bps、100萬元共同本金：Candidate1／2／3／0050的2017–2025倍數為32.980975／2.069402／30.326548／4.840845。凍結規則接續已接觸2026至2026-10-12，累積倍數為91.776131／2.543518／58.683378／8.636925。C1延伸25bps為45.4934倍，成本敏感。2026沒有回饋選參數，但早期已看過，非全新樣本外；全部為研究模擬。

唯一策略執行者portfolio_engine完成五階段751新模擬＋36核對重用基線＋24重複控制＝811紀錄；787參數去重規則，無FAILED。無槓桿、追加本金或為70放寬集中度資格。完整交付12歷史成本、27年度reset、18滾動、24新2026明細；100個事前核心規則×6年前綴訓練，未把全期最佳反填早年。

root完成38原測試＋23新測試、36完整帳務、20原來源及286既有2026原回應指紋、選定trial對交付、按成本接續。XHigh獨立審查57歷史台帳及實際委託，結論在METHOD_REVIEW.md。Candidate2 25bps真實重現的orders/fills/holdings/daily_account/attribution與metrics精確一致，見REPRODUCTION_CHECK70.json。

舊src與原交付不變；Initial_Files、TW_Stock/DATA及WCDAI-0319/002_TW_Stock只讀，無push。所有新檔在research_output。營收歷史仍為PIT代理；新官方快照實際available_at=2026-10-13，不回填截至10/12的驗證。合成分數股數／權益及OHLC觸价是共同研究簡化，非券商實際成交。

兩個已修正錯誤保留證據：C2門檻0.002不能重用舊0.005台帳，invalid_reuse保留，deliver_stage5.py守門後重算；forward70括號語法在首次成功2026前修復，FREEZE70保留nested PRE_VALIDATION_INTERFACE_FIX與舊freeze指紋，未改策略選擇。合併觀察負獲利的positive share已修正為clip(lower=0)，不影響NAV或候選。

閱讀入口README70.md、REPORT70.md與COMBINED_OBSERVATION70.md；狀態及文件SHA在FINAL_ARTIFACTS70.json。需要重現時用reproduce70.py指定新的空白輸出目錄，不重跑751格搜尋、不覆寫交付、不直接執行未加guard的舊delivery helper。原2017–2025至少70倍目標仍未達；若接續研究，沿用成果並建立新版本，任何看過2026後修改仍須揭露，不將已接觸區間當新OOS。
"""
(OUT / "ROOT_CHECKPOINT.md").write_text(checkpoint, encoding="utf-8")
files = ["README70.md", "REPORT70.md", "COMBINED_OBSERVATION70.md", "METHOD_REVIEW.md", "FREEZE70.json", "FREEZE70_before_interface_fix.json", "selected.json", "VERIFIED70.json", "SEARCH_DELIVERY_CHECK.json", "REPRODUCTION_CHECK70.json", "TEST_RESULTS70.json", "ROOT_CHECKPOINT.md", "reproduce70.py", "verify_reproduction70.py", "combined_observation70.py", "finalize70.py", "history/kpi_comparison.csv", "forward/kpi_comparison.csv", "forward/validation_disclosure.json", "combined_observation/kpi_comparison.csv", "forward_revenue/current_snapshot_records.manifest.json"]
manifest = {
    "saved_at_utc": stamp,
    "status": "verified_delivery_original_70x_target_unmet",
    "initial_capital": 1000000,
    "main_cost_bps_per_side": 10,
    "original_target_period": "2017-01-03 to 2025-12-31",
    "target_multiple": 70,
    "original_target_met": False,
    "historical_asset_multiples": historical,
    "extended_observation_cutoff": "2026-10-12",
    "extended_observation_asset_multiples": extended,
    "extended_candidate1_exceeds70": True,
    "extended_observation_does_not_replace_original_target": True,
    "virgin_holdout": False,
    "live_performance_claim": False,
    "frozen_code_hashes_rechecked": len(freeze["code_hashes"]),
    "artifact_sha256": {p: digest(OUT / p) for p in files},
}
(OUT / "FINAL_ARTIFACTS70.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: manifest[k] for k in ("status", "historical_asset_multiples", "extended_observation_asset_multiples", "frozen_code_hashes_rechecked")}, ensure_ascii=False))
