# Azure storage for reporting pipelines

This is an undeployed reference design. [main.bicep](main.bicep) defines an ADLS Gen2 account and an Azure Databricks access connector in the same region. It creates no workspace, jobs, data or user accounts.

## Who can change a report?

The connector’s system-assigned identity has **Storage Blob Delegator** at account scope so Unity Catalog can request user delegation keys. Separate container roles control access to the data.

| Container | Connector role | Intended use |
| --- | --- | --- |
| `landing` | Storage Blob Data Reader | Read original batches. A separate ingestion identity would write them. |
| `curated` | Storage Blob Data Contributor | Publish validated Delta snapshots for reporting. |
| `quarantine` | Storage Blob Data Contributor | Isolate rejected rows for restricted review. |

Contributor includes deletion. One connector can access both output zones. If these zones need independent trust boundaries, split the identities and grants. Reporting users should have access only to published tables.

## Review the template

With Azure CLI and Bicep installed, compile from the repository root. Compilation creates no Azure resources and cannot confirm effective permissions or connectivity.

```sh
az bicep build --file examples/azure/main.bicep --stdout > /tmp/reporting-storage.json
```

## What remains before use

1. **Platform owner** — Select a dedicated resource group in a supported region with the Storage and Databricks providers registered. Deployment requires resource creation permissions and authority to assign Azure roles. The template defaults to the resource group's region and uses locally redundant storage.
2. **Network owner** — Public network access, anonymous blobs and shared keys are disabled. Storage requires HTTPS and TLS 1.2 or later. Arrange private connectivity for the chosen compute, including Blob and DFS endpoints and DNS. Verify both paths from the workload.
3. **Unity Catalog administrator** — Use the connector ID output to create a storage credential in a Unity Catalog workspace. Register three external locations using the account name output. Mark landing read-only. Grant the job identity the necessary privileges. Restrict quarantine to the job and authorized reviewers.
4. **Operator** — Test that the job can read landing but cannot write there. Verify that analysts can query published tables and cannot read rejected rows or underlying files. Set retention, recovery and alert policies before storing sensitive records.

[Microsoft guidance on managed identities](https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/azure-managed-identities) · [Azure storage roles](https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles/storage) · [Private endpoints](https://learn.microsoft.com/en-us/azure/storage/common/storage-private-endpoints) · [Unity Catalog external locations](https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-storage/external-locations-adls)
