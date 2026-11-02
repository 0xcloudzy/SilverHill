# Compose and Kubernetes for the 14 November event

Updated 2 November 2026. Organizer confirms the event is **14 November 2026**
and infrastructure will be operated by one person, without a Kubernetes teammate.
There are approximately 12 days remaining. No cluster has been created or approved.

## What Kubernetes contributes

Kubernetes is a manager for container workloads across a cluster of servers. The
operator declares a desired state, and its control plane schedules workloads and
controllers work to maintain that state. A Pod is the basic scheduled workload
unit and can contain one or more containers. Kubernetes supports health-driven
replacement, resource-based placement, service discovery and controlled rollouts.
See the [overview](https://kubernetes.io/docs/concepts/overview/) and
[self-healing behaviour](https://kubernetes.io/docs/concepts/architecture/self-healing/).

## Difference from the current design

| Concern | SilverHill today / planned Compose deployment | Kubernetes alternative |
| --- | --- | --- |
| Define each team's service | Generator writes bounded per-host Compose files | Generator would write per-team workload/storage/service definitions |
| Choose a host | Fixed team ranges selected by the organizer | Scheduler can place workloads on eligible nodes according to resources/rules |
| Restart crashed process | Local container restart policy | Kubelet restarts containers; workload controllers replace Pods |
| Lose a host | Explicit recovery procedure; not implemented as automatic relocation | Replacement workload can be scheduled elsewhere if capacity, control plane and storage permit |
| Address service | Current fixed game addresses and team source translation | Stable Services/routing must preserve checker destinations and submission identity |
| Team shell/reset | Root-owned broker validates local Docker objects | Broker must be adapted to Kubernetes APIs and restrictive permissions |
| Preserve patched source and flags | Separate bounded persistent volumes still need final validation | Suitable persistent volumes/storage and update strategy still need design/testing |
| Isolate hostile application code | gVisor, mount/resource restrictions and network controls | Still needs runtime isolation, network policy, API permissions and storage boundaries |

This is genuine functionality Kubernetes supplies; the current tools are not a
replacement for its scheduler/control plane. Much of the existing CTF-specific
work (engine integration, VPN identities, checker rules, retention tests and
resource measurements) would still be needed with either choice.

For 70 teams and two services, 140 service instances must remain distinct. Treating
them as replicas behind one shared load balancer would lose per-team identity and
data separation. Those are separate workloads with separate storage/permissions.

Kubernetes does not automatically provide a secure attack–defence environment:
network access must be designed, and policy enforcement depends on the network
plugin. See [multi-tenancy](https://kubernetes.io/docs/concepts/security/multi-tenancy/).
gVisor [can run Kubernetes Pods](https://gvisor.dev/docs/user_guide/quick_start/kubernetes/),
so isolation and orchestration are complementary choices.

## Cost comparison

Kubernetes software is open source. Cost depends on how it is operated.

**Amazon EKS:** AWS currently lists a standard-support cluster fee of **USD 0.10
per cluster-hour**, plus separate worker compute, storage, addresses and networking.
That is USD 2.00 for 20 cluster-hours or USD 28.80 for 12 continuous days, before
credits/taxes and other resources. These are arithmetic examples, not this
account's bill or a complete event quote. An existing EKS cluster's management
fee is separate from worker EC2 runtime; stopping worker machines is not the same
as deleting the managed cluster. Check eligibility and credit coverage before
launching anything. [AWS pricing](https://aws.amazon.com/eks/pricing/).

**Self-managed Kubernetes / K3s:** no EKS managed-cluster fee, but control-plane
components need CPU, memory, disk and ongoing operator attention. They may share
an existing host or require more capacity; do not assume an extra machine is
mandatory or that this consumes no resources. K3s publishes
[hardware/network requirements](https://docs.k3s.io/installation/requirements).

**Compose:** no managed-cluster fee; underlying VM/storage/network usage remains.
The final cost of either design requires representative workload measurements.

## Recommendation for this event

Retain Compose for 14 November given one operator, the remaining rehearsal window
and the need to finish persistent storage, networking, real challenges and recovery.
This recommendation is based on event operations and schedule, not a claim that
Kubernetes is unnecessary at 140 containers or unsuitable for CTFs.

If required recovery/management targets cannot be met with fixed placement, revisit
the choice explicitly. A Kubernetes migration must include tested data persistence,
submission identity, gVisor, team access and host-failure behaviour. It is not a
drop-in change to the existing Compose files. No migration is authorized by this
comparison and no cloud resource has been started for it.
