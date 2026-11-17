$ErrorActionPreference = 'Stop'
foreach ($holdingDays in @(5,10,20,40)) {
 foreach ($lossPct in @(5,10,15)) {
  $accountName = 'fixed_d'+$holdingDays+'_l'+('{0:D2}' -f $lossPct)+'_train_v1'
  if (Test-Path -LiteralPath ('RESULTS/tw-high-winrate-architecture-parameter-study-20261117/'+$accountName+'.json')) { continue }
  python RESULTS/tw-high-winrate-architecture-parameter-study-20261117/train_fixed.py $holdingDays $lossPct
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
 }
}
