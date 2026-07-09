param(
  [string]$ResourceGroup,
  [string]$Source = "data/custom-vision",
  [string]$Container = "raw-catalog",
  [int]$LimitPerCategory = 10
)

if (-not $ResourceGroup) { $ResourceGroup = $rg }
if (-not $ResourceGroup) { throw "Pass -ResourceGroup or set `$rg first." }

$storage = az storage account list -g $ResourceGroup --query "[0].name" -o tsv
$key = az storage account keys list -g $ResourceGroup -n $storage --query "[0].value" -o tsv

Get-ChildItem $Source -Directory | ForEach-Object {
  $category = $_.Name
  Get-ChildItem $_.FullName -File | Select-Object -First $LimitPerCategory | ForEach-Object {
    $blob = "$category/$($_.Name)"
    az storage blob upload --account-name $storage --account-key $key --container-name $Container --file $_.FullName --name $blob --overwrite true | Out-Null
    Write-Host "uploaded $blob"
  }
}
