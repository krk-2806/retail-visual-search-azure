param([string]$Out = "data/products-10k")

New-Item -ItemType Directory -Force $Out | Out-Null
kaggle competitions download -c products-10k -p $Out --unzip
Get-ChildItem $Out -Force
