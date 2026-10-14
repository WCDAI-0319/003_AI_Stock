# 目前模型

唯一目前主線：[c1_execution_activation_20261014/strategies.json](c1_execution_activation_20261014/strategies.json)。選取期間2017–2025，最大化總資產，實際票數上限15；使用者允許上限15/20/25/30均可沿用此設定。

- preopen：盤前確認買力，287.248952倍。
- settled：僅已交割現金，129.580633倍。
- preopen_risk／settled_risk：局部price_light參考，219.652003／108.371222倍。

原始FREEZE與C1_FIXED_RULE都保持byte不變。新的strategies.json只抽取相同設定並綁原FREEZE SHA，没有重新调参。它不是002的Module Version事務或晋升流程。

2026早已曝光，本次只是移存旧diagnostic；不因放新repo就变成新樣本外。模型局限以README/CURRENT_STATUS及主報告為準。
