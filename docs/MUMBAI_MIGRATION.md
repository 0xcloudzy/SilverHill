# Mumbai migration preparation

Decision, 3 November 2026: target Mumbai (`ap-south-1`) for the participant-facing
event deployment, subject to account eligibility, regional quota/availability and
measured latency. The Sydney development host is stopped. No destination EC2,
AMI copy, snapshot copy, storage allocation or network ingress has been created.

The stack is portable; private service images, frozen bundles, source, evidence
and verified backups already exist locally. Preserve the original development
state until a destination restore and participant workflow have been accepted.

## Timing decision

Test the participant workflow with friends on **4 November 2026 IST**, using a
bounded existing-host Sydney session. Defer account upgrade and advanced-feature
activation until afterward and a fresh billing/credit review. Do not schedule or
perform an automatic upgrade. The later Mumbai deployment still needs a measured
latency and acceptance test.

## Account restriction confirmed before migration

The authenticated Mumbai EC2 console reports that this project is assigned to
Sydney and cannot access Mumbai without a Paid Plan upgrade followed by advanced
feature activation. This is the new-sign-up project model, not a claim that all
AWS free-credit accounts universally exclude Mumbai.

AWS documents that [advanced activation](https://docs.aws.amazon.com/accounts/latest/reference/activate-advanced-features.html)
is irreversible and removes existing project spend limits. It also transfers
more account/security administration to the owner. This is a separate billing
and governance decision; no upgrade or activation has been performed. Migration
is held at this gate. Do not create snapshots/copies or destination resources.

[Sanitized account observation](../infra/evidence/mumbai-region-restriction-20261103.json).
A private screenshot records the actual console message. Public Mumbai list
pricing does not establish this account's permission or credit treatment.

## Preparation and cutover checklist

- [x] Record the Mumbai target and participant key/identity model.
- [x] Locate private source/images/evidence and existing backup/restore tooling.
- [x] Refresh one candidate's public Mumbai compute price.
- [x] Read-only check of Mumbai access: denied by current project/plan restrictions.
- [ ] Resolve account/billing/governance decision before destination quota/type checks.
- [ ] Reconcile remaining credits and estimate destination storage, IPv4,
      transfer and any overlap/snapshot charges, then present the bounded proposal.
- [ ] Choose a fresh deployment/restore or a reviewed AMI-copy route. EC2 AMIs are
      regional; an instance is not moved merely by changing the console region.
- [ ] Identify every source-state component requiring a fresh consistent backup;
      preserve database/config/secrets and hashes privately. Older backups are
      not proof of the latest live state.
- [ ] Provision the approved destination and arm independent shutdown protection
      before interactive installation/testing. Keep source compute stopped except
      for any explicitly bounded backup step.
- [ ] Install reviewed pinned runtime components; restore source/images/state,
      verify storage identity and guard-first startup, and preserve rollback.
- [ ] Configure approved VPN ingress and update endpoint/SSH trust privately.
- [ ] Test real Windows VPN, direct team SSH, edit/restart/reset with retained
      data, isolation controls and measured typing/output latency.
- [ ] Reconcile pressure recovery, final checker/scoreboard integration, recovery
      and event-scale/duration gates independently of successful migration.
- [ ] Accept cutover, rotate or revoke temporary profiles and remove temporary
      ingress. Stop destination compute between bounded sessions.
- [ ] Propose old-source retirement separately after acceptance. Deleting original
      disks, snapshots, secrets or backups is not authorized by this checklist.

## Candidate price evidence

AWS's public Mumbai Linux On-Demand feed, checked 3 November 2026, lists
`m7i-flex.large` (2 vCPU / 8 GiB) at **USD 0.10075 per hour for compute**.
That is approximately USD 0.02519 for 15 minutes of compute. Storage, public IPv4,
transfer, snapshots, taxes and credit eligibility are separate; this is not a
final bill, reservation or proof that this account can launch that type.

[Public rate evidence](../infra/evidence/mumbai-price-check-20261103.json).
[AWS AMI-copy documentation](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/CopyingAMIs.html)
documents regional AMIs and possible snapshot storage/data-transfer charges.
