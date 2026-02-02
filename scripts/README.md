# Azure to LikeC4 Diagram Generator

Automatically generate LikeC4 C4 architecture diagrams from Azure subscription resources.

## Quick Start

```bash
# Generate a diagram for a service
python scripts/azure_to_likec4.py \
  --subscription <subscription-name> \
  --service <service-name> \
  --github-repo <optional-github-url>

# Example: Find Your NHS Number service
python scripts/azure_to_likec4.py \
  --subscription nhsuk-fynn-stag \
  --service fynn \
  --github-repo https://github.com/nhsuk/nhsuk.find-your-nhs-number
```

## What It Does

1. **Queries Azure** - Uses `az` CLI to get all resources from the specified subscription
2. **Maps Resources** - Converts Azure resource types to LikeC4 components with appropriate icons
3. **Generates Diagram** - Creates a `.c4` file with:
   - Component definitions
   - Basic relationships
   - Multiple views (system context, container diagram)
4. **Saves File** - Outputs to `c4 Diagrams/<service-name>.c4`

## Prerequisites

- Python 3.8+
- Azure CLI (`az`) installed and authenticated
- Access to the Azure subscription you want to diagram

## Options

| Flag | Required | Description | Example |
|------|----------|-------------|---------|
| `--subscription` | ✅ | Azure subscription name | `nhsuk-fynn-stag` |
| `--service` | ✅ | Service name for the diagram | `fynn` |
| `--github-repo` | ❌ | GitHub repository URL | `https://github.com/nhsuk/...` |
| `--output` | ❌ | Custom output path | `c4 Diagrams/custom.c4` |

## Supported Azure Resources

The script automatically maps these Azure resource types:

### Compute
- App Services (`Microsoft.Web/sites`)
- App Service Plans (`Microsoft.Web/serverfarms`)
- Virtual Machines (`Microsoft.Compute/virtualMachines`)
- Container Instances (`Microsoft.ContainerInstance/containerGroups`)

### Storage
- Storage Accounts (`Microsoft.Storage/storageAccounts`)

### Databases
- Azure SQL (`Microsoft.Sql/servers`)
- Cosmos DB (`Microsoft.DocumentDB/databaseAccounts`)
- PostgreSQL (`Microsoft.DBforPostgreSQL/servers`)
- MySQL (`Microsoft.DBforMySQL/servers`)

### Security & Identity
- Key Vault (`Microsoft.KeyVault/vaults`)
- Managed Identities (`Microsoft.ManagedIdentity/userAssignedIdentities`)

### Messaging
- Service Bus (`Microsoft.ServiceBus/namespaces`)
- Event Hubs (`Microsoft.EventHub/namespaces`)

### Monitoring
- Application Insights (`Microsoft.Insights/components`)
- Log Analytics (`Microsoft.OperationalInsights/workspaces`)

### Networking
- Application Gateway (`Microsoft.Network/applicationGateways`)
- Virtual Networks (`Microsoft.Network/virtualNetworks`)
- CDN Profiles (`Microsoft.Cdn/profiles`)

### AI & Data
- Cognitive Services (`Microsoft.CognitiveServices/accounts`)
- Data Factory (`Microsoft.DataFactory/factories`)

### Testing
- Load Testing (`Microsoft.LoadTestService/loadtests`)

## Output Example

The generated `.c4` file will include:

```likec4
model {
  extend NHSWebsite {
    serviceName = system 'Service Name' {
      description 'Azure resources in subscription...'
      
      // Components are automatically generated
      webApp = component 'app-service-name' {
        description 'Microsoft.Web/sites in uksouth'
        technology 'linux'
        style {
          icon azure:app-services
        }
      }
      
      storage = component 'storage-account-name' {
        description 'Microsoft.Storage/storageAccounts in uksouth'
        style {
          icon azure:storage-accounts
          shape storage
        }
      }
    }
    
    citizen -> serviceName 'uses'
  }
}

views {
  view serviceName-context of serviceName {
    title 'NHS.UK / System Context - Service Name'
    description 'High-level system context'
    include *
    autoLayout LeftRight
  }
  
  view serviceName-container of serviceName {
    title 'NHS.UK / Container Diagram - Service Name'
    description 'Detailed view of all components'
    include citizen, serviceName.*
    autoLayout TopBottom
  }
}
```

## Next Steps After Generation

1. **Review** - Open the generated file and review component names
2. **Add Relationships** - The script creates basic structure; add specific component relationships
3. **Add External Systems** - Define external dependencies (APIs, services, etc.)
4. **Refine Descriptions** - Add more detailed component descriptions
5. **Create Additional Views** - Add specialized views (infrastructure, data flow, etc.)
6. **Preview** - Run `npx likec4 start` to see the diagram

## Using with GitHub Copilot

A custom agent is available at `.github/copilot/azure-likec4-generator.agent.md` that provides step-by-step guidance for creating diagrams. Simply mention this task to GitHub Copilot and it will guide you through the process.

## Troubleshooting

### "Error querying Azure"
- Ensure you're logged in: `az login`
- Check subscription access: `az account show`
- Verify subscription name: `az account list --output table`

### "No resources found"
- Verify the subscription name is correct
- Check you have read permissions on the subscription
- Ensure resources exist in the subscription

### Invalid Icons
- Some Azure icons may not be available in LikeC4
- Check `c4 Diagrams/` for examples of valid icons
- Use `shape` as a fallback (browser, storage, queue, etc.)

## Development

To add support for new Azure resource types:

1. Update `map_azure_type_to_icon()` with the new mapping
2. Optionally update `determine_component_shape()` for shape overrides
3. Test with a subscription that has that resource type
