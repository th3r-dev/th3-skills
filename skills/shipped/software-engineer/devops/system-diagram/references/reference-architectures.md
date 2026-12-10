# Reference architectures: what real production infrastructure looks like

Purpose: tell a system-diagram skill which zones and components a realistic diagram has.
All pages below were opened and read for this file. Anything not stated by the source is marked "(inferred)".
Public material only.

---

## 1. AWS Guidance: containerized three-tier web app (serverless containers)
Source: https://docs.aws.amazon.com/solutions/building-a-containerized-and-scalable-web-application-on-aws/

- Zones/tiers: client -> edge (DNS, CDN, auth) -> API/ingress -> compute (containers) -> data. Official label: "three-tier web application".
- Components, in the official numbered order:
  1. Route 53 (DNS, path-based routing of static vs dynamic)
  2. Cognito (user auth)
  3. CloudFront (CDN for static content)
  4. S3 (static content and backups)
  5. API Gateway (auth, access control, throttling)
  6. Application Load Balancer (internet-facing, multi-AZ)
  7. ECS on Fargate (the app)
  8. DynamoDB (app data)
  9. ECR (image store, pulled by ECS)
  10. CloudWatch (monitoring of everything)
- Paths: browser -> Route 53 -> CloudFront -> S3 (static); browser -> API Gateway -> ALB -> ECS/Fargate -> DynamoDB (dynamic). Side paths: ECR -> ECS (image pull), CloudWatch observes all.
- Diagram grouping: numbered steps, not drawn VPC subnets. Identity and registry are separate side boxes; observability is one box touching everything.
- Note: the AWS diagram does not draw NAT, bastion, CI/CD or backup. Those are omitted at this level.

## 2. AWS Well-Architected (Reliability pillar): multi-tier across three AZs
Source: https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/rel_fault_isolation_multiaz_region_system.html
Companion for subnet detail (community, not official, for the public/private pattern): the AWS Builder Center posts found in search, see Sources.

- Zones: Region -> 3 Availability Zones; tiers repeated in each AZ. Official figure caption: "Multi-tier architecture deployed across three Availability Zones. S3 and DynamoDB are always Multi-AZ automatically. The ELB also is deployed to all three zones."
- Components named in the text: Route 53 (DNS, health checks, failover records, short TTL), ALB/NLB, EC2 Auto Scaling / ECS / EKS / Fargate / VPC-attached Lambda, RDS/Aurora/ElastiCache/Redshift (multi-AZ must be enabled for RDS, ElastiCache, Redshift), S3, EFS, DynamoDB, SQS, Kinesis, EBS.
- Multi-Region add-ons: DynamoDB global tables, Aurora global database, ECR replication, EC2 Image Builder AMI distribution, KMS multi-Region keys, Global Accelerator, EventBridge cross-Region, CloudFormation StackSets, Application Recovery Controller.
- Paths: user -> Route 53 -> ELB (spanning AZs) -> compute per AZ -> data service (replicated across AZs). DR path: primary Region -> warm standby / pilot light Region by continuous replication.
- (inferred, from the community three-tier pattern) the usual drawn detail is public subnets for ALB and NAT gateway, private subnets for app, isolated private subnets for DB, one NAT per AZ.

## 3. AWS EKS: VPC, subnets and endpoint layout (EKS best practices guide)
Sources: https://docs.aws.amazon.com/eks/latest/best-practices/subnets.html , https://docs.aws.amazon.com/eks/latest/best-practices/reliability.html , https://docs.aws.amazon.com/eks/latest/best-practices/networking.html

- Zones: two VPCs. AWS-managed VPC (hidden, holds the Kubernetes control plane, run across three AZs, API servers + etcd) and the customer VPC (nodes, load balancers).
- Recommended layout: at least 2 public + 2 private subnets in 2 AZs. Nodes in private subnets, ELBs in public subnets, NAT gateway per AZ, internet gateway on the public route table.
- Components: cross-account ENIs (X-ENI) linking control plane to nodes, managed node groups / Fargate / Auto Mode / Karpenter, AWS Load Balancer Controller (ALB for Ingress, NLB for Service type LoadBalancer), VPC CNI (pods get VPC IPs), security groups, PrivateLink / gateway endpoints for ECR, S3, EC2 in private-only mode.
- Traffic paths: user -> ALB (public subnet) -> pods (private subnet). Egress: pods -> NAT gateway -> internet. Admin: kubectl -> cluster endpoint (public with CIDR limits, public+private, or private-only reached by VPN).
- Variants the doc names: public-only, public+private, private-only subnets; shared VPC across accounts via AWS RAM; VPC Lattice or Transit Gateway for cross-VPC.
- Official diagrams show: control-plane VPC beside customer VPC, X-ENIs on the boundary.

## 4. Azure Architecture Center: baseline highly available zone-redundant App Service web app
Source: https://learn.microsoft.com/en-us/azure/architecture/web-apps/app-service/architectures/baseline-zone-redundant

- Zones: Internet -> one virtual network with segmented subnets (Application Gateway subnet, App Service integration subnet, private endpoints subnet, optional per-tier subnets). Availability zones for redundancy.
- Components: Application Gateway (L7 LB, single public entry), Azure WAF policy (Prevention mode), App Service (min 2 zone-spread instances), Private Link private endpoints, Private DNS zones (privatelink.azurewebsites.net, etc.), Key Vault (TLS cert, secrets), Azure SQL Database, Blob Storage (ZRS), Azure Monitor + optional health model, DDoS protection on the VNet, NSGs per subnet.
- Inbound: user -> App Gateway public IP -> WAF -> (private DNS resolves to private endpoint) -> App Service via private endpoint.
- Outbound: App Service -> VNet integration -> private endpoint -> Key Vault / SQL / Storage. Public network access disabled on backing services.
- Official diagram groups: virtual network box with subnets inside, PaaS services outside the VNet but reached by private endpoint arrows, Monitor off to the side.

## 5. Azure Architecture Center: baseline AKS
Source: https://learn.microsoft.com/en-us/azure/architecture/reference-architectures/containers/aks/baseline-aks

- Zones: On-premises -> Hub VNet -> Spoke VNet (peered) ; outside VNets: Internet, Key Vault, ACR, Azure Monitor workspace.
- Hub VNet: Azure Firewall subnet, Gateway subnet (VPN/ExpressRoute to on-prem), Azure Bastion subnet, network observability.
- Spoke VNet subnets: Application Gateway, internal LB IPs, cluster nodes (system + user pools), Private Link endpoints (ACR, Key Vault), AKS API server (delegated, private cluster).
- Components: Application Gateway v2 + WAF, Gateway API / Envoy (managed Istio) ingress, private AKS cluster, ACR Premium (private endpoint, geo-replication, Defender scanning), Key Vault (CSI driver), Azure Monitor with Managed Prometheus, Entra ID + Azure RBAC, workload identity per namespace, kubelet identity with AcrPull, Azure Policy, NetworkPolicy.
- Ingress: client -> App Gateway (WAF, TLS) -> internal LB -> Envoy gateway in system pool -> workload pods.
- Egress: all via Azure Firewall through UDRs (NAT gateway or proxy not recommended, no inspection).
- Admin: Azure Bastion native client tunnel to private API server; jump box as alternative.
- Official diagram: numbered flow, hub and spoke as two boxes, on-prem box at the left.

## 6. Google Cloud Architecture Center: scalable and resilient apps
Source: https://docs.cloud.google.com/architecture/scalable-and-resilient-apps

- Zones: Region -> zones; two regions drawn (us-central1, asia-east1) to show multi-regional.
- Components: global external load balancer, web tier in managed instance groups or GKE regional clusters, internal load balancer (L4 or L7), internal/app tier, Cloud Run / App Engine / Cloud Run functions (serverless), Memorystore (Redis cache), Cloud SQL, Spanner, Bigtable, BigQuery, regional persistent disks (two zones), Cloud Monitoring, Cloud Build, Cloud Service Mesh.
- Paths: user -> global external LB (nearest healthy region) -> web tier -> internal LB -> app tier -> cache -> database. Service-to-service via mesh or internal LB with retries and circuit breakers.
- The page does not mention a CDN.

## 7. Google Cloud: enterprise application blueprint on GKE (and a minimal GKE template)
Sources: https://docs.cloud.google.com/architecture/blueprints/enterprise-application-blueprint/architecture , https://docs.cloud.google.com/application-design-center/docs/single-region-gke

- Zones (blueprint): org with environment folders development / nonproduction / production. Per environment: Shared VPC host project, GKE fleet in service projects, one project per tenant for databases/buckets/Pub/Sub. Production = 2 clusters in 2 regions; non-prod = 2; dev = 1.
- Components: private GKE clusters (control plane via Private Service Connect), Cloud NAT for pod egress, Cloud Load Balancing multi-region with one anycast IP + GKE Gateway API, Certificate Manager, Cloud Armor, Cloud Service Mesh + Certificate Authority Service, Cloud Build + Artifact Registry + Cloud Deploy + Binary Authorization, AlloyDB with cross-region replication, Cloud Logging/Monitoring, Container Threat Detection, Workload Identity Federation, Connect gateway for admin access.
- Paths: user -> anycast LB (Armor, certs) -> Gateway -> pods in nearest cluster -> tenant AlloyDB. CI/CD: build -> registry -> deploy pipeline promoting dev -> non-prod -> prod with the same signed artifact.
- Minimal template (single region): one GKE Standard cluster, one autoscaling node pool (1 to 3 nodes), public DNS-endpoint control plane, ClusterIP service (reachable only inside the cluster). Useful as the "small" contrast.

## 8. Cloudflare reference architecture (edge, WAF, tunnel, zero trust)
Sources: https://developers.cloudflare.com/reference-architecture/architectures/security/ , https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/

- Zones: users/devices -> Cloudflare anycast edge (about 330 cities; every server runs the full stack, so one pass) -> origin / private networks. Control plane in private core servers.
- Layers: L3 (Magic Transit, network firewall), L4 (Spectrum), L7 (WAF, rate limiting, DDoS, API Shield, Bot Management).
- Public path: DNS -> nearest data center -> WAF / bot / DDoS / cache in one pass -> origin (TLS mode set per zone; Authenticated Origin Pulls, mTLS, Keyless SSL).
- Private path: cloudflared (outbound-only, no inbound listener or public IP), multiple connectors per tunnel; WARP / Mesh device agent; Access (identity and device policy) in front of private apps; Gateway (SWG) for outbound user traffic; IdP via SAML/OIDC/SCIM.
- Also in platform: Workers, R2, D1, KV, Queues for logic and storage on the edge.
- Diagram idea the page supports: arrows from the origin to the edge for tunnels (connection direction is outbound from origin), not from edge to origin.

## 9. OpenShift 4 on-premises (bare metal / vSphere IPI) load balancing
Source: https://www.redhat.com/en/blog/using-integrated-load-balancing-with-on-premises-openshift-4-ipi

- Zones: one shared L2 broadcast domain / subnet for all nodes (needed for VRRP). Node roles: control plane, compute.
- Endpoints: api.<cluster>.<domain> -> API VIP -> control plane :6443; *.apps.<cluster>.<domain> -> Ingress VIP -> HAProxy router pods on compute nodes :80/443; api-int -> machine config :22623 (cluster nodes only, no VIP).
- Components: keepalived (VRRP) holding two VIPs, HAProxy-based ingress controller (Ingress Operator), DNS records you supply, MetalLB for extra LoadBalancer services, optional external LB (HAProxy on a VM or appliance) in place of the VIPs on bare metal IPI; UPI gives full control of LB.
- Caveat in the source: all ingress goes through one node at a time; failover takes seconds.
- Related Red Hat docs (found by search, not fully read): https://docs.redhat.com/en/documentation/openshift_container_platform/4.20/html-single/ingress_and_load_balancing

## 10. Classic DMZ + internal zones (perimeter firewall pattern)
Source: https://en.wikipedia.org/wiki/DMZ_(computing) (secondary source; NIST SP 800-41r1 was fetched but the PDF text could not be extracted here, so it is not cited for content)

- Zones: Internet / external, DMZ, internal LAN. Two layouts: single firewall with three legs (external, DMZ, internal), or dual "back-to-back" firewalls (perimeter firewall allows only DMZ-bound traffic; internal firewall allows DMZ traffic only from inside).
- DMZ hosts: web, mail relay, FTP, VoIP, reverse proxy, application firewall.
- Internal hosts: databases, user mail store, private LAN. DMZ hosts reach them only through limited, controlled connections.
- Not in the source (inferred): a separate management/admin zone with bastion or jump host, a VPN concentrator for remote staff, a log/SIEM host, and a DNS split (public in the DMZ, internal inside).

## 11. Small-team setup: one or a few VMs, managed pieces around it
Sources for the pieces: https://docs.gitlab.com/administration/reference_architectures/1k_users/ (single-node layout), https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/ (outbound-only origin access). The assembly below is (inferred), not a published diagram.

- GitLab 1k-user reference (published): one 8 vCPU / 16 GB node runs Rails, Gitaly, PostgreSQL, Redis, Sidekiq and local storage together; Prometheus scrapes all of them; no HA. Optional external PostgreSQL and object storage; backups are the recovery mechanism.
- Typical assembly (inferred): DNS + CDN/proxy -> one reverse proxy (nginx/HAProxy/Caddy) on a VM, TLS terminated there -> app containers (docker compose) on the same VM -> managed Postgres (or Postgres container with backups) and Redis -> object storage bucket for uploads and backups. Transactional email provider (SMTP/API) and error tracker as third parties. CI (GitHub Actions / GitLab CI) builds an image, pushes to a registry, a deploy step pulls and restarts over SSH. Uptime check + metrics/log shipper. Admin by SSH key (or tunnel / VPN), firewall opening only 80/443.
- This is the case where tiers are collapsed: "app + worker + DB" may be one box.

## 12. Stack Overflow (published footprint, 2016 edition)
Source: https://nickcraver.com/blog/2016/02/17/stack-overflow-the-architecture-2016-edition/

- Zones: primary data center (New York) + disaster recovery (Colorado); four ISPs; edge routers; firewalls; core network.
- Components and counts: 4 HAProxy load balancers, 4 edge routers (ASR), 2 Fortinet firewalls, 2 Nexus core switches, 9 IIS web servers (+2 dev/meta), 3 service-tier servers (tag engine, Providence API), 2 Redis (cache + pub/sub), 2 Redis for ML, 3 Elasticsearch per data center, 4 SQL Server in NY (AlwaysOn, 2 clusters with a Colorado replica).
- Path: CloudFlare DNS -> ISPs -> BGP edge routers -> HAProxy (TLS, host routing, rate limit) -> IIS web (L1 HTTP cache, L2 Redis) -> service tier -> SQL Server (source of truth) / Elasticsearch (search) / Redis. Websockets (about 500k concurrent) run on the web tier.
- Takeaway: a famous site draws about 10 distinct component types; network gear and DR site are part of the real picture.

## 13. Shopify: pods architecture
Source: https://shopify.engineering/a-pods-architecture-to-allow-shopify-to-scale ; context from search results: https://shopify.engineering/e-commerce-at-scale-inside-shopifys-tech-stack

- Zones: many "pods", each with its own isolated datastores (MySQL shard, Redis, Memcached); each pod has a pair of data centers (active + recovery). App servers, job workers and load balancers are shared and talk to one pod at a time.
- Components: load balancer with a routing component "Sorting Hat" (adds a pod header), Rails app servers, job workers, per-pod MySQL/Redis/Memcached, "Pod Mover" for failover (about a minute).
- Path: request -> load balancer -> Sorting Hat picks pod -> app server reads header -> that pod's datastores.
- Takeaway: the diagram's main idea is isolation cells, not tiers. (Kafka and OpenResty/Lua LB details come from the search snippet; not verified from the page itself.)

## 14. Discord: messages data path
Source: https://discord.com/blog/how-discord-stores-trillions-of-messages

- Components: API monolith -> Rust "data services" (one gRPC endpoint per DB query, request coalescing, consistent-hash routing by channel) -> ScyllaDB (replacing a 177-node Cassandra cluster; about 72 nodes now). Local SSD mirrored to persistent disk. Migrator tool with SQLite checkpoints.
- Takeaway: an intermediate "data service" layer between app and DB is a real pattern; a diagram can show it as its own box.

---

# Components a realistic system diagram usually has (synthesis)

Marked (inferred) where it is my generalization across the sources above rather than a stated rule.

| Zone | Typical components | Seen in | Often omitted from the top-level view? |
|---|---|---|---|
| Clients | browser, mobile app, partner system, device agent (WARP) | 1, 8, 12 | No. Always the left edge. |
| Edge / DNS / CDN / WAF | Route 53 / Azure DNS / Cloudflare, CloudFront, App Gateway + WAF, Cloud Armor, DDoS protection, anycast IP | 1, 4, 5, 7, 8, 12 | DNS and DDoS are often implicit or a small badge. WAF is drawn when security is the story. |
| Ingress / LB | ALB/NLB, App Gateway, Cloud LB, HAProxy, ingress controller / gateway (Envoy), VIP + keepalived, API Gateway | 1, 2, 3, 4, 5, 7, 9, 12 | Internal LBs and VIPs are often folded into the arrow. |
| Compute / app | ECS/Fargate, EC2 ASG, EKS/AKS/GKE node pools, App Service, IIS, Rails monolith, workers | all | Worker/job processes often omitted unless they matter. |
| Async / messaging | SQS, Kinesis, EventBridge, Pub/Sub, Kafka, Redis queues, Sidekiq (inferred from 1,2,7,11,13) | 2, 7, 13 | Frequently omitted from top-level. Draw it when the async path is the topic. |
| Cache | Redis/Memcached/ElastiCache/Memorystore | 2, 6, 12, 13 | Sometimes a small chip next to the DB. |
| Data / storage | RDS/Aurora/Cloud SQL/AlloyDB/Azure SQL/SQL Server, DynamoDB, object storage (S3/Blob), search (Elasticsearch) | all | Replicas and standby usually shown as a second box or a label ("multi-AZ"). |
| Identity | Cognito, Entra ID, workload identity, IAM roles, IdP (SAML/OIDC), Access policies | 1, 5, 7, 8 | Mostly omitted as arrows; show as one box or a separate view. |
| Secrets / certs | Key Vault, Secrets Manager (inferred), Certificate Manager | 4, 5, 7 | Often omitted or a side box. |
| Third-party integrations | payment, email/SMS provider, SaaS APIs, error tracker (inferred) | 11 (inferred) | Draw as external boxes on the right, outside the boundary. |
| CI/CD and registry | GitHub Actions/GitLab CI, Cloud Build, Artifact Registry, ECR, ACR, Cloud Deploy, Binary Authorization | 1, 5, 6, 7 | Very often moved to a separate "delivery" view. |
| Observability | CloudWatch, Azure Monitor + Prometheus, Cloud Monitoring, Prometheus (GitLab), log/trace stack | 1, 4, 5, 6, 7, 11 | One side box with a dashed "all" line, or omitted. |
| Admin / bastion / VPN | Azure Bastion, jump box, VPN/ExpressRoute gateway, Connect gateway, SSH, cloudflared/Access | 3, 5, 7, 8, 10 | Commonly omitted from user-flow diagrams and moved to a "management/access" view. |
| Network plumbing | VPC/VNet, subnets, NAT gateway, firewall (Azure Firewall), private endpoints, peering, Transit Gateway, security groups/NSGs | 2, 3, 4, 5, 7 | Subnets drawn as boxes; NSG/SG rules, route tables and NAT are usually omitted. |
| Backup / DR | cross-AZ replicas, cross-Region replication, standby Region, pilot light, DR data center, snapshots, geo-replicated registry | 2, 5, 7, 12, 13 | Usually a separate DR view or a dashed second site. |

## Patterns worth encoding in the skill (mostly inferred from the set)
- Official diagrams carry numbered flow steps (1, 4, 5, 8) and a short caption; boxes are grouped by boundary (Region, AZ, VNet, subnet, hub/spoke, environment folder).
- User-flow arrows run client -> edge -> LB -> compute -> data; management, CI/CD and observability arrows are thinner or dashed (inferred).
- Egress is a first-class path in network-heavy diagrams (NAT in 3, Azure Firewall in 5, Cloud NAT in 7).
- Tunnels invert the arrow: the origin connects outbound (8).
- Small setups collapse tiers into one VM (11, GitLab 1k); large setups multiply by cell/pod/region (7, 13).
- Managed PaaS services sit outside the VNet box but connect by private endpoint (4, 5).

# Sources (all opened)
1. https://docs.aws.amazon.com/solutions/building-a-containerized-and-scalable-web-application-on-aws/
2. https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/rel_fault_isolation_multiaz_region_system.html
3. https://docs.aws.amazon.com/eks/latest/best-practices/subnets.html
4. https://docs.aws.amazon.com/eks/latest/best-practices/reliability.html
5. https://docs.aws.amazon.com/eks/latest/best-practices/networking.html
6. https://learn.microsoft.com/en-us/azure/architecture/web-apps/app-service/architectures/baseline-zone-redundant
7. https://learn.microsoft.com/en-us/azure/architecture/reference-architectures/containers/aks/baseline-aks (first 100k characters read; the rest not)
8. https://docs.cloud.google.com/architecture/scalable-and-resilient-apps
9. https://docs.cloud.google.com/architecture/blueprints/enterprise-application-blueprint/architecture
10. https://docs.cloud.google.com/application-design-center/docs/single-region-gke
11. https://docs.cloud.google.com/architecture/best-practices-vpc-design
12. https://developers.cloudflare.com/reference-architecture/architectures/security/
13. https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/
14. https://www.redhat.com/en/blog/using-integrated-load-balancing-with-on-premises-openshift-4-ipi
15. https://en.wikipedia.org/wiki/DMZ_(computing)
16. https://docs.gitlab.com/administration/reference_architectures/ and https://docs.gitlab.com/administration/reference_architectures/1k_users/
17. https://nickcraver.com/blog/2016/02/17/stack-overflow-the-architecture-2016-edition/
18. https://shopify.engineering/a-pods-architecture-to-allow-shopify-to-scale
19. https://discord.com/blog/how-discord-stores-trillions-of-messages
Search-result-only (not opened, context only): https://shopify.engineering/e-commerce-at-scale-inside-shopifys-tech-stack , https://builder.aws.com/content/3KIlL6eQlTSy0K99D8VHjBgrCfV/building-a-tier-architecture-on-aws-a-practical-end-to-end-guide , https://docs.redhat.com/en/documentation/openshift_container_platform/4.20/html-single/ingress_and_load_balancing
Tried and failed: NIST SP 800-41r1 PDF (no text extraction), AWS web-hosting whitepaper (redirects to marketing page), AWS EKS prescriptive-guidance page (404).
