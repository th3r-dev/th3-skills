# System / architecture / deployment / network diagram notation: public sources

Every bullet is stated by the page cited. Anything marked "(inferred)" is not.

## 1. C4 model

- Abstractions: Person (actors, roles, personas), Software system (made of containers), Container (an application or data store), Component (inside a container), Code (classes, interfaces, functions). https://c4model.com/abstractions
- Levels used for diagrams: System Context, Container, Component, plus a Deployment diagram per environment. Code level is optional (inferred from the abstractions page; not stated as a diagram level there).
- System Context: the system in scope as one box in the centre, the people who use it, and the systems it directly connects to. Show people and systems, not technologies, protocols or low-level detail. Audience is everyone, including non-technical. https://c4model.com/diagrams/system-context
- Container: containers inside one system, how responsibilities are split, the major technology choices, and how containers communicate. Audience is technical. Leave out clustering, load balancers, replication and failover, because those vary by environment; put them in deployment diagrams. https://c4model.com/diagrams/container
- Component: the components inside one container, each with responsibilities and technology. Not recommended by default; draw only when it adds clear value. https://c4model.com/diagrams/component
- Deployment: how software system and container instances map onto infrastructure within one environment (production, staging). Elements are deployment nodes (physical servers, VMs, Docker containers, execution environments), which can nest, plus instances placed on nodes. Infrastructure nodes (DNS, load balancers, firewalls) are supporting content. https://c4model.com/diagrams/deployment
- Cloud provider icons used in a deployment diagram must be explained in the key. https://c4model.com/diagrams/deployment
- Notation checklist (from the notation page):
  - Title states type and scope, e.g. "System Context diagram for My Software System".
  - Every diagram has a key/legend covering shapes, colours, border styles, line types and arrowheads. This includes UML/ArchiMate/SysML diagrams.
  - Acronyms are understandable to all audiences or defined in the key.
  - Every element states its type (Person, Software System, Container, Component), carries a short description of its responsibilities, and containers/components name their technology.
  - Each line is one-way and labelled to match its direction and intent. Avoid vague one-word labels. Container-to-container lines carry the technology or protocol.
  - Colours are not prescribed. Keep them consistent within and across diagrams, and allow for black-and-white printing and colour blindness.
  https://c4model.com/diagrams/notation

## 2. Cloud provider guidance

### AWS
- Official icon page covers the icon packages only: icons are simple, check you use current icons because libraries may hold legacy sets, packages are released quarterly. No group or arrow rules on that page. https://aws.amazon.com/architecture/icons/
- Group, arrow and label rules come from the AWS icon deck's guidelines slides. I read a SlideShare copy of the deck, not the AWS-hosted file (the AWS zip exceeded the fetch limit):
  - Every group has an icon and a label. Nested groups need at least 0.05 inch of buffer on all sides. Use a generic group only if the presets do not fit. Do not resize group icons or build groups from unapproved icons.
  - Icons: use at predefined size, colour and format. Do not crop, flip, rotate or reshape.
  - Arrows: use the preset Open Arrow (size 4). Straight lines and right angles where possible, diagonal only when a right angle is impossible.
  - Labels: separate from the icon, 12pt Arial, at most two lines. "AWS" or "Amazon" appears with the service name. A short form (Amazon EC2) only after the full name has appeared in the document.
  - Numbered callouts: one size per diagram, consistent placement, ordered left to right, top to bottom, or clockwise. No letters or symbols.
  https://www.slideshare.net/slideshow/awsarchitectureiconsdeckforlightbg04282023-2pptx/258567384
- AWS networking best-practices community conventions (hosted on aws.github.io):
  - Do not recolour official icons; use icons only for what they represent.
  - Transparent background. Text and lines on it use #7E7E7E. Contrast target 4.5:1 (the page admits #7E7E7E gives about 4.1:1).
  - Solid lines for primary connections and containers, dashed for secondary. Open arrowheads over closed. Minimum line 1 pt.
  - Labels centred under the icon, short. Use callouts, not embedded explanatory text. Minimum 12px font.
  - Do not rely on colour alone ("double encoding"). Keep diagrams simple and split across several when needed.
  - File: PNG, at most 1200px wide, readable at 700px, under 500KB, with alt text and a matching .drawio source.
  - The page gives no nesting-depth or step-numbering rules.
  https://aws.github.io/aws-networking-best-practices/community/conventions/
- Nesting order for AWS: Account, Region, VPC, Availability Zone, Subnet, resources. I found this only as a third-party convention and a search summary, not in an AWS-authored page I opened. Treat as (inferred) from AWS's group set. Its Well-Architected guidance does support the public/private split: keep resources out of public subnets unless they must receive inbound public traffic. https://docs.aws.amazon.com/wellarchitected/latest/framework/sec_network_protection_create_layers.html (surfaced by search, not opened)

### Azure
- Icon guidance: put the product name near the icon, use icons as they appear in Azure, never crop, flip, rotate or distort them, and never use Microsoft product icons to represent your own product. SVG download only, no Visio stencils. https://learn.microsoft.com/en-us/azure/architecture/icons/
- Well-Architected diagram practices (concrete rules):
  - Always use arrows. For two-way communication prefer two separate flows over a double arrow. Single-ended arrows run from the initiator (client) to the dependency (server).
  - Label every icon, grouping container and relationship that is not obvious from context.
  - Be consistent in colours, casing, icon sizes, line weights, line types, arrowheads and border styles across the whole diagram set.
  - Be accurate: do not draw a PaaS service inside a subnet if it is actually reached over a private endpoint.
  - Include metadata: title, description, last updated date, author, version. Keep a change log once a diagram is shared.
  - Include a compact legend if line or border style carries meaning (e.g. solid = synchronous, dashed = asynchronous).
  - Layer rather than overload: context, then container, then a focused component or sequence diagram.
  - Store diagram sources in the same repository as the workload.
  - Do not use vendor logos for generic blocks such as an "API gateway".
  https://learn.microsoft.com/en-us/azure/well-architected/architect-role/design-diagrams
- The same page lists diagram types: context, high-level system/container, block, component, deployment, data-flow (with trust boundaries and protocols), sequence, network connectivity, state, and others. For network it suggests one diagram for east-west traffic and another for north-south. It names C4 as an optional specification. Same URL.
- Azure's own example (baseline App Service) nests: virtual network, then three subnets, with the Application Gateway, private endpoints and integration subnet each in its own subnet. Region, zone and subscription grouping are not described on that page. https://learn.microsoft.com/en-us/azure/architecture/icons/

### Google Cloud
- The cloud.google.com/architecture/icons page redirected to docs.cloud.google.com and returned 404 when fetched. The rules below come from Google's "Official Icons & Solution Architectures" Slides deck, which I opened directly. https://docs.google.com/presentation/d/1fD1AwQo4E9Un6012zyPEb7NvUAGlzF6L-vo5DbUe4NQ/htmlpresent
- Zones: 2px rounded corners, no shadows. User zones pad 16px all sides. Project zones pad 16px top and 24px on the other three sides. Cards inside a zone have 8px spacing.
- Zone fill colours are semantic: project/cloud provider #F6F6F6, user #FFFFFF, system #F1F8E9, on-prem/colo #EFEBE9, external SaaS #FFEBEE, region #ECEFF1, zone #FFF3E0, subnetwork #EDE7F6, Kubernetes cluster #FCE4EC, pod #E8F5E9, account #E8EAF6, firewall #FBE9E7.
- Implied grouping vocabulary: account, project, region, zone, subnetwork, instance group, Kubernetes cluster, pod. Nesting order is not written out as a rule; region contains zone is inferred from the zone list.
- Paths: primary path 2pt solid blue (#4284F3), secondary 2pt solid grey (#9E9E9E), optional paths dashed, success green, failure red.
- Flow starts at user and device elements on the left and goes to cloud elements. Title and footer bars optional. Product without its own icon uses the generic Google Cloud icon. Optional component: 2pt dashed outline.

## 3. Kubernetes

- The kubernetes/community icon set provides one icon per resource in PNG, SVG and a generated Visio stencil, each in labelled and unlabelled form. Covered resources include pod, deployment, replicaset, statefulset, daemonset, job, cronjob, hpa, service, endpoints, ingress, networkpolicy, configmap, secret, volume, pv, pvc, storageclass, namespace, role/rolebinding, serviceaccount, crd. Control plane icons: api server, scheduler, controller manager, cloud controller manager, etcd, kubelet, kube-proxy, node, control plane. The README's example shows an exposed Pod with three replicas. The Kubernetes logo is not in the set. Licence Apache-2.0 or CC-BY-4.0. https://github.com/kubernetes/community/tree/master/icons
- Cluster structure to draw: a control plane (kube-apiserver, etcd, scheduler, controller-manager, optional cloud-controller-manager) and worker nodes running kubelet, kube-proxy (optional) and a container runtime. Addons: DNS, dashboard, monitoring, logging. https://kubernetes.io/docs/concepts/overview/components/
- Typical drawing order: cluster boundary, then namespace box, with ingress, then service, then pods nested or fanned out inside. (inferred; no source I opened prescribes this layout. The icon README shows only service and pod replicas.)
- Show namespace as a group and put the node as an outer box only when placement matters (inferred).

## 4. Network diagrams

- Physical diagram: cables, devices, and how they are physically connected. Logical diagram: how data moves and how devices communicate. https://www.techtarget.com/it-infrastructure/tip/Logical-vs-physical-topology-Whats-the-difference
- Logical L2/L3 diagram should show enough layer 2 and 3 detail to diagnose a fault with ping and traceroute: routers and gateways (including HSRP/VRRP), broadcast domains (VLANs), IP ranges and DHCP scopes, known fixed IPs, infrastructure servers (DNS, DHCP, AAA), zoning including firewalls, VRFs if needed, utility VLANs and whether they route. https://johnoraw.gitbook.io/gettingstarted/guidance-on-writing/industry-documents/logical-diagrams
- VLAN label: ID, name, description, plus the IPv4 range. Do not draw switches in a logical diagram, and do not draw individual PCs, only a total count. Same URL.
- Companion VLAN table kept consistent with the diagram: VLAN ID and/or location, IP range, CIDR/mask, gateway, native and discard VLANs, node count. Same URL.
- Physical diagram holds cabling, rack positions, patch panel ports and room locations; it leaves out IPs and VLANs unless needed. This came from a search summary of third-party guides (Domotz, Lucidchart), which I did not open; treat as secondary. https://blog.domotz.com/?p=27852
- IPAM model for annotation: aggregates contain prefixes, which nest and can hold ranges (often DHCP scopes) and addresses. Prefixes carry a role and status and belong to a VRF, so overlapping space is distinguishable. The page does not cover VLANs. https://netboxlabs.com/docs/netbox/en/stable/features/ipam/
- Azure's network connectivity diagram shows network segmentation, failure points, and ingress/egress points, with separate east-west and north-south views. https://learn.microsoft.com/en-us/azure/well-architected/architect-role/design-diagrams
- Trust boundaries: Azure's DFD guidance says flows crossing trust boundaries should be annotated with protocol and encryption. Same URL. DMZ and port labels: no source I opened states a rule; labelling zone names and ports on firewall-crossing links follows from this (inferred).
- Cisco: I did not find a Cisco documentation standard page. Nothing here is attributed to Cisco.

## 5. Diagrams as code: when to pick which

- Structurizr DSL: one model, many views. A workspace holds a model (software systems, containers, components, deploymentEnvironment with nestable deploymentNode, infrastructureNode and instances) and views (systemContext, container, component, deployment) plus styles. Pick it for C4 with consistent views from one model. https://docs.structurizr.com/dsl/language
- Mermaid architecture-beta: text, renders in Markdown hosts. Groups, services, edges with side anchors (T/B/L/R), junctions, nesting with `in`. Built-in icons are cloud, database, disk, internet, server. Beta: syntax may change, group IDs cannot be edge ends, layout overlaps can occur. Pick it for small diagrams embedded in docs. https://mermaid.js.org/syntax/architecture.html
- D2: declarative text to diagram, CLI with watch mode, themes, layouts. Pick it for hand-written diagrams with good default styling. (The page I opened covered only the overview; container and layout-engine details are not confirmed.) https://d2lang.com/tour/intro/
- mingrammer/diagrams (Python): Diagram, Cluster (nestable), Node (provider icon classes such as aws, gcp, k8s, onprem), Edge with `>>`, `<<`, `-`. Pick it for cloud infrastructure diagrams with vendor icons from code. Rendering engine not stated on the page I read. https://diagrams.mingrammer.com/docs/getting-started/examples
- draw.io: GUI with AWS shape libraries and templates, an "AWS / Groups" library, export to PNG, SVG, JPEG, PDF with an embedded editable copy, embeds in Confluence, GitHub, Notion. Pick it when a human needs to hand-tune layout. https://www.drawio.com/blog/aws-diagrams

## Sources

- https://c4model.com/abstractions
- https://c4model.com/diagrams/notation
- https://c4model.com/diagrams/system-context
- https://c4model.com/diagrams/container
- https://c4model.com/diagrams/component
- https://c4model.com/diagrams/deployment
- https://aws.amazon.com/architecture/icons/
- https://www.slideshare.net/slideshow/awsarchitectureiconsdeckforlightbg04282023-2pptx/258567384 (third-party copy of the AWS icon deck)
- https://aws.github.io/aws-networking-best-practices/community/conventions/
- https://learn.microsoft.com/en-us/azure/architecture/icons/
- https://learn.microsoft.com/en-us/azure/well-architected/architect-role/design-diagrams
- https://docs.google.com/presentation/d/1fD1AwQo4E9Un6012zyPEb7NvUAGlzF6L-vo5DbUe4NQ/htmlpresent (Google Cloud official icons deck)
- https://github.com/kubernetes/community/tree/master/icons
- https://kubernetes.io/docs/concepts/overview/components/
- https://www.techtarget.com/it-infrastructure/tip/Logical-vs-physical-topology-Whats-the-difference
- https://johnoraw.gitbook.io/gettingstarted/guidance-on-writing/industry-documents/logical-diagrams
- https://netboxlabs.com/docs/netbox/en/stable/features/ipam/
- https://docs.structurizr.com/dsl/language
- https://mermaid.js.org/syntax/architecture.html
- https://d2lang.com/tour/intro/
- https://diagrams.mingrammer.com/docs/getting-started/examples
- https://www.drawio.com/blog/aws-diagrams
- Not opened, surfaced by search only: https://docs.aws.amazon.com/wellarchitected/latest/framework/sec_network_protection_create_layers.html, https://blog.domotz.com/?p=27852
