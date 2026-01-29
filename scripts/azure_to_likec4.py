import subprocess
import json
from typing import Dict, List, Any

SUBSCRIPTION_ID = "nhsuk-rsinclair-dev"

def get_azure_resources() -> List[Dict[str, Any]]:
    """Query Azure resources using Azure CLI."""
    cmd = [
        "az", "resource", "list",
        "--subscription", SUBSCRIPTION_ID,
        "--output", "json"
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(result.stdout)

def map_azure_type_to_icon(resource_type: str) -> str:
    """Map Azure resource types to LikeC4 Azure icons."""
    type_mapping = {
        "Microsoft.Web/sites": "azure:app-services",
        "Microsoft.Storage/storageAccounts": "azure:storage-accounts",
        "Microsoft.Sql/servers": "azure:azure-sql",
        "Microsoft.DocumentDB/databaseAccounts": "azure:cosmos-db",
        "Microsoft.KeyVault/vaults": "azure:key-vaults",
        "Microsoft.ServiceBus/namespaces": "azure:azure-service-bus",
        "Microsoft.Web/serverfarms": "azure:app-service-plans",
        "Microsoft.Insights/components": "azure:application-insights",
        "Microsoft.OperationalInsights/workspaces": "azure:log-analytics-workspaces",
        "Microsoft.Network/applicationGateways": "azure:application-gateway",
        "Microsoft.Network/virtualNetworks": "azure:virtual-networks",
        "Microsoft.Compute/virtualMachines": "azure:virtual-machine",
    }
    return type_mapping.get(resource_type, "azure:azure")

def sanitize_name(name: str) -> str:
    """Sanitize resource name for use as LikeC4 identifier."""
    # Replace invalid characters with underscore
    sanitized = name.replace("-", "_").replace(".", "_").replace("/", "_").replace(" ", "_")
    # Remove any other special characters
    sanitized = ''.join(c if c.isalnum() or c == '_' else '_' for c in sanitized)
    # Ensure it doesn't start with a number
    if sanitized and sanitized[0].isdigit():
        sanitized = f"res_{sanitized}"
    return sanitized

def generate_likec4_component(resource: Dict[str, Any], resource_group: str) -> tuple[str, str]:
    """Generate LikeC4 component definition for an Azure resource.
    Returns (component_code, component_id)."""
    component_id = sanitize_name(resource["name"])
    resource_type = resource["type"]
    icon = map_azure_type_to_icon(resource_type)
    location = resource.get("location", "unknown")
    
    component = f"""
      component {component_id} '{resource["name"]}' {{
        description '{resource_type} in {location}'
        style {{
          icon {icon}
        }}
      }}"""
    return component, component_id

def generate_likec4_model(resources: List[Dict[str, Any]]) -> str:
    """Generate complete LikeC4 model from Azure resources."""
    
    # Group resources by resource group
    resource_groups: Dict[str, List[Dict]] = {}
    for resource in resources:
        rg = resource.get("resourceGroup", "unknown")
        if rg not in resource_groups:
            resource_groups[rg] = []
        resource_groups[rg].append(resource)
    
    likec4_code = """specification {
}

model {
  AzureEnvironment = system 'Azure Environment - nhsuk-rsinclair-dev' {
    description 'Azure resources in subscription nhsuk-rsinclair-dev'
"""
    
    # Track component IDs per resource group for relationships
    rg_component_ids: Dict[str, List[str]] = {}
    
    # Generate components grouped by resource group
    for rg_name, rg_resources in resource_groups.items():
        rg_system_name = sanitize_name(rg_name)
        likec4_code += f"\n    {rg_system_name} = system '{rg_name}' {{\n"
        likec4_code += f"      description 'Resource Group: {rg_name}'\n"
        
        component_ids = []
        for resource in rg_resources:
            component_code, component_id = generate_likec4_component(resource, rg_name)
            likec4_code += component_code
            component_ids.append(component_id)
        
        rg_component_ids[rg_system_name] = component_ids
        likec4_code += "\n    }\n"
    
    likec4_code += "  }\n\n"
    
    # Generate bidirectional relationships between all components in each resource group
    likec4_code += "  // Relationships within resource groups\n"
    for rg_system_name, component_ids in rg_component_ids.items():
        if len(component_ids) > 1:
            likec4_code += f"\n  // {rg_system_name} relationships\n"
            for i, comp1 in enumerate(component_ids):
                for comp2 in component_ids[i+1:]:
                    likec4_code += f"  AzureEnvironment.{rg_system_name}.{comp1} -> AzureEnvironment.{rg_system_name}.{comp2} 'connected'\n"
                    likec4_code += f"  AzureEnvironment.{rg_system_name}.{comp2} -> AzureEnvironment.{rg_system_name}.{comp1} 'connected'\n"
    
    likec4_code += """
}

deployment {
  environment dev 'Development Environment' {
    azureUKSouth = zone 'Azure UK South' {
      instanceOf AzureEnvironment
    }
  }
}

views {
  view azure_overview of AzureEnvironment {
    title 'Azure Resources - nhsuk-rsinclair-dev'
    description 'Overview of Azure resources'
    include *
    autoLayout TopBottom
  }

  view azure_deployment {
    title 'Azure Deployment - nhsuk-rsinclair-dev'
    description 'Deployment view of resource groups in UK South'
    include *
    autoLayout TopBottom
  }
}
"""
    
    return likec4_code

def main():
    """Main execution function."""
    print("Querying Azure resources...")
    resources = get_azure_resources()
    print(f"Found {len(resources)} resources")
    
    print("\nGenerating LikeC4 code...")
    likec4_code = generate_likec4_model(resources)
    
    output_file = "Azure-Resources.c4"
    with open(output_file, "w") as f:
        f.write(likec4_code)
    
    print(f"\nLikeC4 code written to {output_file}")

if __name__ == "__main__":
    main()