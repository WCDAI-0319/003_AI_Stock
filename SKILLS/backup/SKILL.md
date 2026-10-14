---
name: backup
description: Use before changing unique local state that Git cannot restore, or when saving a durable executor handoff.
---

# Backup

1. 先判斷 Git／既有來源／結果 manifest 是否已可恢復；可恢復者保存指標，避免整樹複製。
2. 僅對唯一、無其他副本的本機狀態建立任務範圍內備份；不修改唯讀來源。
3. 核備份檔可讀與身分，指標記在 TASK；不要再寫完整研究敘事。

完成：必要狀態可恢復，路徑與身分明确；備份未成為第二套現行資料。
