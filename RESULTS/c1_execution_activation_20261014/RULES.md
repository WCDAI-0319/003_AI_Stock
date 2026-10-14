# 已凍結C1規則與更新入口

完整機讀參數：FREEZE.json.selected／risk_references；action_limit=15/20/25/30均對應同funding最終actual15cap設定。不要將legacy cfg.funding_mode=contingent解讀成今日預計賣股融資；真正執行政策由外層settings.funding控制。

固定選股核心沿用C1_FIXED_RULE.json与原signals_cash.targets：m10/20/60動能係數0.5/0.35/0.15，基礎n6每日更新，營收i1_i2按available_at、120日fresh檢查，不fresh中性。price>=5、流動性>=20m、causal domestic universe500；股票與市場MA60、市场弱势目标95%；target rank buffer3固定保留top18旧target，权重score^0.75。实际持仓可超18，退出未成交及事件尾数照帐。

preopen最大投報：outer实际15票、最多8经济意图、BUY前收×0.99、一般SELL前收×1.005、原BUY误差2%NAV/SELL1%NAV，sell_first；退出target=0标的优先，exit SELL前收×1.0、退出误差0.2%NAV。已有正target且至少1研究单位持仓采用稳定误差门槛BUY3%/SELL1.5%，新进标的仍2%。预留主買單后，原target總曝險>=90%且0050無原target时，0050停泊上限20%NAV，保留2%NAV buffer，BUY前收×1.0；全部整数拆票后仅用已确认未预留买力，仍计入8意图/15票。主target资金需求足够时先出售所需停泊部位，这些计划卖款不预付本批BUY。

settled最大投報：outer实际15票、最多15经济意图、BUY前收×0.985、一般SELL×1.015、原误差2%/1%，sell_first，退出优先且exit SELL×0.99/退出误差0.2%。无ETF停车及额外stable_gate。

价格BUY向下、SELL向上舍入台股价格tick；优先拆整张1000与整数零股，实际全部票<=cap，多余票不提交。价带按tick取整，涨跌停采用昨收±10%研究边界，非已认证实际除权参考价。2017–2020-10-25零股盘后收盘代理，之后盘中零股自09:10合成时钟启用；队列/零股OHLC/容量为研究假设。每晨由昨收、旧仓和待交割决定一次整批；不得用当日OHLC、action或volume调整计划，事件/缺昨价只在成交层标STALE取消。

资金：SettlementBook T+2按包含春节交割专用日的calendar；preopen existing confirmed receivables arriving<=buydue minus liabilities, settled bank minus all pendingpayables。没有当日尚未成交SALE给买单融资。book逐一future due-day余额>=0；真实银行日内付款次序、券商preopen购买力仍待确认。

price_light参考：正常权重与上述规则相同，仅风险active才降曝险75%/50%；判据、2日确认、25百分点恢复与事件峰值重置见REPORT/LocalRisk代码与RISK_DESIGN_ASSUMPTIONS。未知wallet20不填0；价格恢复优先于慢风险，新ETF停泊风险期禁用。它不是最大複利定案。

重現命令（PowerShell，在AI選股根目錄）：

```powershell
$env:PYTHONPYCACHEPREFIX=Join-Path (Get-Location) 'research_output/cache/pycache'
python research_output/c1_execution_activation_20261014/run_study.py --phase history
python research_output/c1_execution_activation_20261014/run_finalize.py --phase rolling
python research_output/c1_execution_activation_20261014/run_finalize.py --phase freeze
python research_output/c1_execution_activation_20261014/run_study.py --phase publish
python research_output/c1_execution_activation_20261014/run_forward.py
python research_output/c1_execution_activation_20261014/verify_delivery.py
python research_output/c1_execution_activation_20261014/analyse_results.py
```

更新入口：evaluate_frozen.py --help。输入panel.npz包含codes,dates,open/high/low/close,volume,actions及原语意字段；targets.npz必须含targets,dates,codes，日期股号与panel绑定；calendar JSON含dates且覆盖末交易后两交割日。targets须由相同固定signal_config与available_at财报/营收历史产生，不可以今天公布值回填过去。全部新cache与calendar也必须放research_output。--start YYYY-MM-DD选择fresh账戶首交易日并保留前报价anchor；提供的panel没有前一報價列時明确拒絕，假日起日取首個較晚交易日；未指定则从整个panel开始连续模拟。完整再跑延长日期是更新simulation，不重新优化；输出到本轮continuations/新名称，拒绝覆写。

各完整明细csv.gz可由pandas.read_csv读取，股票code需dtype=str保留0050。指标命名/费用/停泊含义以REPORT和cash_decomposition为准。NEW输入分析结果在其metadata标独立验算pending，不冒称本轮已验证。
