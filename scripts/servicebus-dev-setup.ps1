# One-off bootstrap of a dev Service Bus queue. Phase 7 replaces this with Bicep,
# at which point delete these resources (az group delete) and let the pipeline own them.
#
#   az login                         # once
#   az account show                  # confirm it is the Pay-As-You-Go subscription
#   .\scripts\servicebus-dev-setup.ps1 -Namespace sb-sdlc-learn-<something-unique>

param(
    [Parameter(Mandatory)][string]$Namespace,   # globally unique, 6-50 chars, letters/digits/hyphens
    [string]$ResourceGroup = "rg-sdlc-learn-dev",
    [string]$Location = "centralindia",
    [string]$Queue = "notes-events"
)
$ErrorActionPreference = "Stop"

az group create -n $ResourceGroup -l $Location --tags project=sdlc-learn | Out-Null

# Basic tier: cheapest, queues only (no topics). Plenty for this project.
az servicebus namespace create -g $ResourceGroup -n $Namespace -l $Location `
    --sku Basic --tags project=sdlc-learn | Out-Null

# max-delivery-count 3: a failing message is dead-lettered after 3 attempts (default is 10).
az servicebus queue create -g $ResourceGroup --namespace-name $Namespace -n $Queue `
    --max-delivery-count 3 | Out-Null

# Entra ID access instead of keys: give YOUR signed-in identity send+receive on this namespace.
$me = az ad signed-in-user show --query id -o tsv
$scope = az servicebus namespace show -g $ResourceGroup -n $Namespace --query id -o tsv
az role assignment create --assignee $me --role "Azure Service Bus Data Owner" --scope $scope | Out-Null

Write-Host "Done. Role assignments can take a few minutes to take effect."
Write-Host "Set SERVICEBUS_NAMESPACE=$Namespace in services\worker\.env (gitignored)."
