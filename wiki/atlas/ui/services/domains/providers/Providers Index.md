---
title: Services — domains/providers
type: atlas-index
path: frontend/src/services/domains/providers
confidence: high
verified: 2026-12-02
updated: 2026-12-06
verified: 2026-12-06
tags: [type/index, domain/atlas-ui]
---

# Services — domains/providers

The provider services — capability, model browsing, configuration, scheduling, usage and local-occupancy clients.


## Inventory

- [[atlas/ui/services/domains/providers/defaultProviderService|defaultProviderService]]
- [[atlas/ui/services/domains/providers/modelBrowserService|modelBrowserService]]
- [[atlas/ui/services/domains/providers/providerConfigService|providerConfigService]]
- [[atlas/ui/services/domains/providers/schedulerService|schedulerService]]
- [[atlas/ui/services/domains/providers/usageService|usageService]]
- [[atlas/ui/services/domains/providers/curatedModelsService|curatedModelsService]] — curated model list API client
- [[atlas/ui/services/domains/providers/capabilitiesService|capabilitiesService]] — the capability read-out's client
- [[atlas/ui/services/domains/providers/occupancyService|occupancyService]] — local daemon occupancy, read
- [[atlas/ui/services/domains/providers/discoveryService|discoveryService]] — the first-run local read + the adopt press
- [[atlas/ui/services/domains/providers/swapHandoff|swapHandoff]] — the cross-tab swap request (no HTTP)
Backend modules are not documented in this fold: the two that were filed here now live in the Services Map, at
[[atlas/services/providers/ollamaCloudModelBrowser|OllamaCloudModelBrowser]] and
[[atlas/services/providers/providerDiscoveryService|ProviderDiscoveryService]].
