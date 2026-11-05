# SilverHill network risk assessment and IT discussion brief

Prepared 5 November 2026 for the planned 14 November event. This document
describes evidence, remaining controls and residual risks. It is not a claim of
institutional approval, a legal opinion, an insurance policy or a guarantee
against denial of service or additional charges.

## Status and scope

- Intended activity: authorized exploitation of deliberately vulnerable game
  applications, capture of synthetic flags, and repair of teams' own services.
- DoS/DDoS, flooding, infrastructure attacks and testing unrelated targets are
  outside the proposed competition scope and must be prohibited in published rules.
- Destination isolation, restricted team SSH, gVisor/resource limits and bounded
  storage have been exercised in scoped AWS pilots. Specific evidence and gaps
  remain in [checked_test.md](../checked_test.md).
- One Windows participant completed VPN, shell, edit, restart and source reset.
  This did not certify a complete scored game or event-scale flood resistance.
- The inspected Azure host has existing club workloads. The migrated ARM
  deployment, common workspace, campus restrictions and per-team network rate
  controls are not yet deployed or accepted.
- VPN encryption, gVisor, fixed VM sizing and firewall allowlists reduce different
  risks; none alone prevents DDoS or creates a hard financial cap.

## Risks and treatment

| What can happen | Evidence and present protection | Required next control / owner | Residual limitation |
| --- | --- | --- | --- |
| A participant directly attacks an unrelated Internet/cloud target from their laptop | Cloud container/VPN rules do not cover traffic outside the tunnel. No campus enforcement is verified. | IT: isolated event network, approved destination/port restrictions, per-device traffic limits and incident handling. Account for DHCP/DNS/captive portal requirements. | A VPN profile cannot force an unmanaged laptop to use the tunnel. Rules and participant acknowledgment supplement technical enforcement. |
| A participant probes college systems or another laptop | VPN-side game allowlists block unlisted destinations in the tested topology. The campus LAN is a separate path. | IT: client isolation and explicit restrictions on access to campus ranges from the event segment; verify IPv4 and IPv6. | A separate SSID alone does not establish isolation. |
| A compromised challenge/workspace attacks unrelated Internet targets | Owned internal bridge, explicit application TCP allowlists, host blocking and IPv6 drops exercised in AWS fixtures. | Organizers: port and re-verify on Azure and the new workspace; deny arbitrary public egress and metadata/management access. | Default cloud networking must not be assumed to enforce this; a host compromise is a separate risk. |
| A participant floods an allowed challenge endpoint | Destination allowlists permit that target. CPU/RAM/PID/disk limits bound some effects, not traffic volume. | Organizers: fair per-team/per-device bandwidth, packet/connection and request limits, aggregate limits, abnormal-traffic alerts and revocation. Validate permitted attacks and legitimate checks. | Allowed traffic can still exhaust an application. Caps reduce impact; they do not guarantee availability. |
| An expensive request stalls the application without high bandwidth | Application acceptance tests and resource caps give partial coverage. Real-service pressure recovery has an unresolved failed probe. | Challenge authors/organizers: bounded inputs/concurrency/timeouts, non-destructive regression tests, recovery and checker fairness checks. | Application flaws remain intentional; infrastructure must contain failures rather than promise every request is safe. |
| CPU/memory/process exhaustion affects other teams | Finite service CPU/RAM/PID limits and non-root runsc configurations exist. | Organizers: ARM gVisor verification, measured full-host capacity, workspace/helper limits, reserved controller/checker capacity and monitoring. | Per-container limits do not establish aggregate capacity or eliminate host failure. |
| Disk, inode or log exhaustion stops services | Separate bounded source/data filesystems, mount checks and rotated application logs exist; real-service pressure recovery remains open. | Organizers: validate final storage profiles, disk/inode alerts, bounded audit logs and recovery without losing prior flags/data. | A full bounded application disk can still break that service; shared host disk reserve also matters. |
| Someone accesses another team's shell, volumes or host controls | Assigned-account forced SSH broker, target/runtime/mount validation and wrong-team/injection/forwarding refusals were tested in scoped pilots. | Organizers: repeat against ARM and common workspace; keep host shell, Docker socket and other-team mounts unavailable. | Implementation bugs and runtime vulnerabilities remain possible; this is defense in depth. |
| VPN or team SSH credentials leak | Separate VPN device identities and team-scoped SSH authentication exist. Revocation has scoped synthetic evidence. | Organizers: private credential delivery, per-device inventory, tested loss/revocation/rotation, named incident response. | Shared team SSH key theft affects that team. Download-link revocation does not revoke downloaded credentials. |
| A student bypasses bans with stolen identities or causes attribution confusion | Enrolled peers and authenticated team accounts provide useful identities. Current coverage is not final event logging. | Organizers and IT: retain minimal time-stamped credential/traffic metadata and campus client mappings under agreed retention/access rules. | Public IP alone can represent many users behind NAT; do not accuse a person solely from an IP address. |
| An external attacker floods the public VPN/web endpoint | Cloud provider baseline network protection exists; our private ingress tests are not DDoS certification. | Cloud owner/organizers/IT: minimize public exposure, review provider tier, source restrictions where practical, monitor and agree an upstream escalation/isolation procedure. | VM-side filtering occurs after traffic reaches the cloud link. Paid protection and bill relief are conditional. |
| Cloud charges increase from traffic, logging or extra resources | Fixed resource profiles and scoped shutdown practices reduce some exposure. Remaining credit and billing responsibility are unverified. | Cloud owner: approve budget and resource types, avoid unapproved autoscaling/paid services, cap operational traffic/logs, monitor and authorize event-resource isolation/deallocation. | Budget alerts are delayed notifications, not an automatic cap. Traffic/storage and already-incurred costs remain. |
| College Internet becomes congested even if cloud controls work | No campus bandwidth acceptance test has been recorded. | IT: per-device and aggregate limits before the campus uplink, network monitoring, a named operator and a disconnect mechanism. | Many individually limited clients can still create a large aggregate load. |
| Public scoreboard, management or existing club services are disrupted | Team access is separated from host management in tested pilots. Existing Azure CTFd services are running on a shared host. | Organizers/cloud owner: protect admin endpoints, preserve existing services, back up and agree changes; reserve resources or separate controller if justified. | Stopping the shared Azure VM also interrupts unrelated club workloads; agree a targeted incident action first. |
| Wrong routes, IPv6 or DNS bypass the intended boundaries | Specific IPv4/IPv6/DNS fixtures were tested on AWS. | Organizers/IT: choose non-conflicting VPN subnets and repeat end-to-end IPv4/IPv6/DNS tests on final campus and Azure paths. | Historical fixture results cannot certify a new topology. |
| Failure to restore services/data or correct scores after an incident | Scoped backup/reboot/reset evidence exists, but final real-service recovery and scored challenge flow remain open. | Organizers: bounded complete-game and backup/recovery rehearsal, documented pause/incident policy and records. | A successful shell/reset test does not establish score recovery or full event readiness. |

## Controls that must not be overstated

1. An allowlist restricts destinations, not request volume to an allowed target.
2. CPU/RAM limits do not cap campus bandwidth, cloud traffic charges or all host overhead.
3. Disabling a VPN peer blocks its authenticated tunnel access, not every packet
   that the same laptop can send directly. IT may also need to block that device.
4. Fixed VMs avoid automatic compute scale-out only if autoscaling and additional
   deployments are actually disabled or controlled. Other charges remain possible.
5. Monitoring detects problems; it is not prevention. Final rate thresholds and
   response times must be set using legitimate workload measurements.
6. No destructive/flood test is authorized by this document. Acceptance tests
   should demonstrate limits with bounded, non-disruptive traffic and agreed
   owners; follow provider policies for any separate authorized testing service.

## Tor: meaning and suitability

Tor is a privacy network. For an ordinary public website, a Tor client typically
uses an entry relay, middle relay and exit relay. The destination generally sees
the exit relay's address rather than the campus public IP. The campus still
carries the connection to Tor and its bandwidth use.

Tor Browser only routes its own traffic. Installing it does not automatically
route SSH, scripts or other applications. Tor carries TCP streams; our WireGuard
transport uses UDP, so it is not a drop-in carrier for the current VPN. Other
TCP applications can be deliberately configured for Tor, but that would require
a different design and fresh routing, identity and performance tests.

Tor anonymity is not DDoS prevention, authorization, financial protection or a
transfer of responsibility. It cannot make disallowed attacks acceptable. A
multi-relay path also introduces performance variability we have not evaluated
for interactive SSH, checks or event traffic. Do not treat public Tor relays as
the event's flood-absorption infrastructure.

Tor onion services are a different option: a service is published at a .onion
address without a public exit relay. That is a different architecture, not a
configuration toggle or proof of DoS immunity. If IT intended onion hosting,
clarify this explicitly before assessing it.

Recommendation for this event: retain authenticated, scoped WireGuard access
with destination and traffic controls, subject to IT approval. Do not add Tor
merely to hide the college IP or imply that liability disappears.

## What to agree with IT and the cloud owner

- Exact event/test dates, times, venue, expected concurrent devices and on-call contacts.
- Designated cloud destination IPs/domains/ports and non-conflicting private subnets.
- IT-owned event-network isolation, destination restrictions, pre-uplink rate
  controls and IPv4/IPv6 treatment. Verify captive-portal/DNS requirements.
- Organizer-owned tunnel, application, workspace and cloud egress limits, plus
  the permitted activity scope and disqualification policy.
- Named people who can block a campus device, revoke credentials, disable event
  connectivity, preserve evidence and contact the provider/account owner.
- Cloud subscription/billing owner, approved spend, remaining credit and expiry,
  provider policies and responsibility for incident-related charges. IT and the
  authorized institutional/account representatives must settle liability;
  campus Wi-Fi use, VPN routing or Tor do not decide it by themselves.
- Minimal audit metadata, who can access it and when it is deleted; avoid logging
  flags, passwords, private keys and unnecessary request contents.
- A pre-event non-destructive verification and full-workload rehearsal. Record
  passed checks, gaps, residual risk and explicit approval before release.

Suggested meeting statement:

> We are requesting approval for authorized application testing within a bounded
> competition network, not permission for DoS or attacks on unrelated systems.
> Some isolation controls passed earlier pilots; campus enforcement, Azure
> migration and traffic-rate controls still require implementation and review.
> We cannot guarantee zero risk or zero additional charges. We propose a joint
> control review, a bounded rehearsal and written agreement on incident handling
> and billing responsibility. Tor changes privacy properties, not that duty.

## Acceptance checklist

- [ ] IT confirms event network design and required campus permissions.
- [ ] Cloud owner confirms permitted activity, budget, resources and incident authority.
- [ ] Final endpoint allowlists and campus-range/client isolation are verified.
- [ ] Per-device/team and aggregate traffic/concurrency limits are set and tested non-disruptively.
- [ ] Final Azure workspace/container public-egress and metadata denial are verified.
- [ ] Device/team credential revocation and campus blocking procedures are rehearsed.
- [ ] IPv6/DNS/route-conflict checks pass on final participant paths.
- [ ] Monitoring, log bounds, evidence retention and targeted emergency isolation are operational.
- [ ] Existing club workloads and backups have an approved change/recovery plan.
- [ ] Final load, scoring and real-service recovery checks pass.
- [ ] Residual risk and billing/incident responsibilities are accepted by authorized parties.

## Primary references checked 5 November 2026

- [Azure DDoS tiers and baseline protection](https://learn.microsoft.com/en-us/azure/ddos-protection/ddos-protection-sku-comparison): baseline protection is not blanket financial protection; the listed cost-protection feature differs by paid tier and terms.
- [Azure budgets](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets): budgets notify; they do not stop resources or consumption.
- [Azure testing policy](https://learn.microsoft.com/en-us/azure/security/fundamentals/pen-testing) and [AWS testing policy](https://aws.amazon.com/security/penetration-testing/): ordinary testing permission is not permission for DoS/flooding; review the applicable full terms.
- [Tor introduction](https://support.torproject.org/about-tor/introduction/what-is-tor/), [TCP application scope](https://support.torproject.org/about-tor/how-tor-works/overview/), [Browser traffic scope](https://support.torproject.org/tor-browser/features/managing-identities/) and [onion services](https://community.torproject.org/onion-services/overview/).

This document does not purchase, enable or deploy any cloud or campus service.
