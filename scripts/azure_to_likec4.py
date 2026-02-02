#!/usr/bin/env python3
"""
Azure to LikeC4 Diagram Generator

Automatically generates LikeC4 diagrams from Azure subscription resources.
Integrates with the existing NHS.UK C4 diagrams workspace structure.

Usage:
    python azure_to_likec4.py --subscription <subscription-name> --service <service-name> [--github-repo <repo-url>]

Example:
    python azure_to_likec4.py --subscription nhsuk-fynn-stag --service fynn --github-repo https://github.com/nhsuk/nhsuk.find-your-nhs-number
"""

import subprocess
import json
import argparse
import sys
from typing import Dict, List, Any, Tuple, Optional
from pathlib import Path


def get_azure_resources(subscription_name: str) -> List[Dict[str, Any]]:
    """Query Azure resources using Azure CLI."""
    print(f"Querying Azure resources from subscription: {subscription_name}")
    cmd = [
        "az", "resource", "list",
        "--subscription", subscription_name,
        "--output", "json"
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        resources = json.loads(result.stdout)
        print(f"✅ Found {len(resources)} resources")
        return resources
    except subprocess.CalledProcessError as e:
        print(f"❌ Error querying Azure: {e.stderr}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ Error parsing Azure response: {e}", file=sys.stderr)
        sys.exit(1)


def map_azure_type_to_icon(resource_type: str) -> str:
    """Map Azure resource types to LikeC4 Azure icons."""
    type_mapping = {
        # Compute
        "Microsoft.Web/sites": "azure:app-services",
        "Microsoft.Web/serverfarms": "azure:app-service-plans",
        "Microsoft.Compute/virtualMachines": "azure:virtual-machine",
        "Microsoft.ContainerInstance/containerGroups": "azure:container-instances",
        
        # Storage
        "Microsoft.Storage/storageAccounts": "azure:storage-accounts",
        
        # Databases
        "Microsoft.Sql/servers": "azure:azure-sql",
        "Microsoft.DocumentDB/databaseAccounts": "azure:cosmos-db",
        "Microsoft.DBforPostgreSQL/servers": "azure:azure-database-postgre-sql-server",
        "Microsoft.DBforMySQL/servers": "azure:azure-database-mysql-server",
        
        # Security & Identity
        "Microsoft.KeyVault/vaults": "azure:key-vaults",
        "Microsoft.ManagedIdentity/userAssignedIdentities": "azure:managed-identities",
        
        # Messaging
        "Microsoft.ServiceBus/namespaces": "azure:azure-service-bus",
        "Microsoft.EventHub/namespaces": "azure:event-hubs",
        
        # Monitoring
        "Microsoft.Insights/components": "azure:application-insights",
        "Microsoft.OperationalInsights/workspaces": "azure:log-analytics-workspaces",
        
        # Networking
        "Microsoft.Network/applicationGateways": "azure:application-gateway",
        "Microsoft.Network/virtualNetworks": "azure:virtual-networks",
        "Microsoft.Cdn/profiles": "azure:cdn-profiles",
        
        # AI & Data
        "Microsoft.CognitiveServices/accounts": "azure:cognitive-search",
        "Microsoft.DataFactory/factories": "azure:data-factories",
        
        # Testing
        "Microsoft.LoadTestService/loadtests": "azure:load-testing",
    }
    return type_mapping.get(resource_type)


def determine_component_shape(resource_type: str) -> Optional[str]:
    """Determine the shape for a component based on resource type."""
    shape_mapping = {
        "Microsoft.Storage/storageAccounts": "storage",
        "Microsoft.ServiceBus/namespaces": "queue",
        "Microsoft.Sql/servers": "storage",
        "Microsoft.DocumentDB/databaseAccounts": "storage",
    }
    return shape_mapping.get(resource_type)


def generate_likec4_component(resource: Dict[str, Any]) -> Tuple[str, str]:
    """Generate LikeC4 component definition for an Azure resource.
    Returns (component_code, component_id)."""
    component_id = sanitize_name(resource["name"])
    resource_type = resource["type"]
    location = resource.get("location", "unknown")
    
    # Build component definition
    component = f"      {component_id} = component '{resource['name']}' {{\n"
    component += f"        description '{resource_type} in {location}'\n"
    
    # Determine technology tag if available
    if "kind" in resource:
        component += f"        technology '{resource['kind']}'\n"
    
    # Add style block
    icon = map_azure_type_to_icon(resource_type)
    shape = determine_component_shape(resource_type)
    
    if icon or shape:
        component += "        style {\n"
        if icon:
            component += f"          icon {icon}\n"
        if shape:
            component += f"          shape {shape}\n"
        component += "        }\n"
    

def generate_likec4_model(resources: List[Dict[str, Any]], service_name: str, subscription_name: str) -> str:
    """Generate complete LikeC4 model from Azure resources."""
    
    # Group resources by resource group
    resource_groups: Dict[str, List[Dict]] = {}
    for resource in resources:
        rg = resource.get("resourceGroup", "unknown")
        if rg not in resource_groups:
            resource_groups[rg] = []
        resource_groups[rg].append(resource)
    
    # Start building the model (no specification - it's in Common-Components.c4)
    likec4_code = "model {\n\n"
    
    # External systems
    likec4_code += f"  extend NHSWebsite {{\n\n"
    likec4_code += f"    {service_name} = system '{service_name.replace('-', ' ').title()}' {{\n"
    likec4_code += f"      description 'Azure resources in subscription {subscription_name}'\n\n"
    
    # Track all component IDs
    all_component_ids = []
    
    # Generate components
    for rg_name, rg_resources in resource_groups.items():
        likec4_code += f"      // Resource Group: {rg_name}\n"
        
        for resource in rg_resources:
            # Skip non-core resources
            if resource["type"] in ["Microsoft.Portal/dashboards", "Microsoft.Insights/actiongroups", 
                                   "Microsoft.Insights/metricalerts", "Microsoft.Insights/scheduledqueryrules",
                                   "Microsoft.Insights/activityLogAlerts", "Microsoft.Insights/webtests"]:
                continue
                
            component_code, component_id = generate_likec4_component(resource)
            likec4_code += f"{component_code}\n\n"
            all_component_ids.append(component_id)
    
    likec4_code += "    }\n\n"
    
    # Add basic relationships (citizen to system)
    likec4_code += f"    // User interactions\n"
    likec4_code += f"    citizen -> {service_name} 'uses'\n\n"
    
    likec4_code += "  }\n"
    likec4_code += "}\n\n"
    
    # Generate views
    likec4_code += "views {\n\n"
    
    # System context view
    likec4_code += f"  view {service_name}-context of {service_name} {{\n"
    likec4_code += f"    title 'NHS.UK / System Context - {service_name.replace('-', ' ').title()}'\n"
    likec4_code += f"    description 'High-level system context'\n\n"
    likec4_code += f"    include *\n\n"
    likec4_code += f"    style citizen {{\n"
    likec4_code += f"      color muted\n"
    likec4_code += f"    }}\n\n"
    likec4_code += f"    autoLayout LeftRight\n"
    likec4_code += f"  }}\n\n"
    
    # Container view
    likec4_code += f"  view {service_name}-container of {service_name} {{\n"
    likec4_code += f"    title 'NHS.UK / Container Diagram - {service_name.replace('-', ' ').title()}'\n"
    likec4_code += f"    description 'Detailed view of all components within the system'\n\n"
    likec4_code += f"    include citizen, {service_name}.*\n\n"
    likec4_code += f"    autoLayout TopBottom\n"
    likec4_code += f"  }}\n\n"
    
    likec4_code += "}\n"
    
    return likec4_code

def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(
        description='Generate LikeC4 diagrams from Azure subscription resources',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Example:
  python azure_to_likec4.py --subscription nhsuk-fynn-stag --service fynn
  python azure_to_likec4.py --subscription nhsuk-fynn-stag --service fynn --output "c4 Diagrams/fynn.c4"
        """
    )
    
    parser.add_argument('--subscription', required=True, 
                       help='Azure subscription name')
    parser.add_argument('--service', required=True,
                       help='Service name (used for file naming and system naming)')
    parser.add_argument('--github-repo', 
                       help='Optional GitHub repository URL for documentation')
    parser.add_argument('--output',
                       help='Output file path (default: c4 Diagrams/<service>.c4)')
    
    args = parser.parse_args()
    
    # Query Azure resources
    resources = get_azure_resources(args.subscription)
    
    if not resources:
        print("⚠️  No resources found in subscription", file=sys.stderr)
        sys.exit(1)
    
    # Generate LikeC4 code
    print(f"\n📝 Generating LikeC4 code for service: {args.service}")
    likec4_code = generate_likec4_model(resources, args.service, args.subscription)
    
    # Determine output file
    if args.output:
        output_file = Path(args.output)
    else:
        output_file = Path(__file__).parent.parent / "c4 Diagrams" / f"{args.service}.c4"
    
    # Create directory if it doesn't exist
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Write to file
    output_file.write_text(likec4_code)
    
    print(f"✅ LikeC4 diagram written to: {output_file}")
    
    if args.github_repo:
        print(f"📚 GitHub repository: {args.github_repo}")
        print(f"   (You may want to add this as a link in the diagram)")
    
    print(f"\n💡 Next steps:")
    print(f"   1. Review the generated diagram at: {output_file}")
    print(f"   2. Add relationships between components as needed")
    print(f"   3. Run 'npx likec4 start' to view the diagram")

if __name__ == "__main__":
    main()