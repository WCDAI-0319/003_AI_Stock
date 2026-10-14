---
name: release
description: Use when packaging, freezing or publishing an authorized version or delivery; preserve old identities and verify the actual artifact.
---

# Release

1. 讀 TASK 授權範圍，確認交付、必要檢查與未驗限制已明列。
2. 新策略版本另存規則與輸入身分；凍結後不改舊 bytes，LATEST_MODEL 只指向已採用版本。
3. 只對 003 提交／發布，不攜金鑰、原始行情、本機路徑或快取。
4. 核實際 commit／遠端／適用 CI，保存一次發布紀錄；API 不可用時如實說明驗證範圍。

完成：已授權交付可取得、版本一致，研究／工具認證界線清楚；無額外 Job 或 ACK 門檻。
