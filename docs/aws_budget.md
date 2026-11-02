# AWS credit and runtime budget

Checked 2 November 2026, for the 14 November event. Public list prices were
retrieved from AWS; [selected rate evidence](../infra/evidence/aws-price-check-20261102.json)
is saved. This is a planning illustration, not a final allocation or account bill.

## Proposed fleet, not provisioned

| Role | Quantity and illustration | USD/hour |
| --- | --- | --- |
| Game control/database | 1 × m7i.xlarge, 4 vCPU / 16 GiB | 0.2520 |
| Challenge hosts | 2 × m7i.xlarge, 4 vCPU / 16 GiB each | 0.5040 |
| VPN gateway | 1 × m7i-flex.large, 2 vCPU / 8 GiB | 0.1197 |
| Compute subtotal | 14 vCPUs total | 0.8757 |
| Public IPv4 illustration | Four addresses × USD 0.005/address-hour | 0.0200 |
| Compute plus these addresses | Storage/traffic separate | **0.8957** |

The four-public-address assumption is a conservative illustration, not final
network design. Do not add a managed NAT gateway, load balancer, EKS cluster or
other paid service without separately estimating and approving it.

## Bounded planning envelope

| Item | Assumption | USD |
| --- | --- | --- |
| Full fleet | 20 hours total across setup, rehearsal and the five-hour event | 17.9140 |
| Separate development host | 20 hours × (0.1197 compute + 0.005 public IPv4) | 2.4940 |
| Storage/transfer/backups | Planning allowance; actual quantities not measured | 10.0000 |
| Contingency | Planning reserve, not an incurred charge | 10.0000 |
| Total envelope | Before actual credits/tax treatment | **40.4080** |

This fits comfortably below a nominal USD 120 credit balance if that balance
remains substantially available and the charges are eligible. The displayed USD
120 was an earlier account observation, not a freshly reconciled remaining
balance. Existing consumption must be reconciled; this estimate does not establish
zero prior cost. The 20-hour figures are totals, not daily allowances or permission
for extra runtime. Stop the development host while a full fleet is running where
possible. Organizer now delegates routine bounded testing within the discussed
budget and asks before significant or unexpected spending/expansion. The completed
storage test reused the existing development host/disk with a ten-minute shutdown
and five-minute command; no new paid resource is needed. This does not authorize
unbounded retries, continuous hosting or an increased fleet.

Using the project's earlier conservative INR 100/USD planning conversion and an
18% tax reserve gives approximately INR 4,768 for this envelope. That is arithmetic,
not a live exchange rate, tax ruling or proof of reimbursement eligibility. Keep
the agreed INR 5,000 ceiling and confirm institutional invoice requirements.

## What could change the estimate

- Real service CPU/RAM/storage demand has not been profiled at 70-team scale.
  Larger challenge hosts or more services require a revised quote before purchase.
- Storage and outbound traffic are estimates. EBS keeps charging for provisioned
  disks after compute stops; private backup retention and actual traffic matter.
- An additional rehearsal, longer sessions or new managed services change total cost.
- Credit eligibility, actual remaining balance, expiry, taxes and the account plan
  must be checked before the final launch. No automatic spend cap is implemented.

Keeping this entire illustrative fleet up continuously for 12 days would cost
about **USD 257.96 in compute/public IPv4 alone**, exceeding USD 120. The event
plan relies on short scheduled sessions, not an always-running fleet.

No resources were launched to make this estimate. Final capacity and the complete
five-hour rehearsal remain unverified; an affordable fleet is not a capacity proof.

Sources: [AWS EC2 pricing](https://aws.amazon.com/ec2/pricing/on-demand/),
[AWS Sydney Linux feed](https://b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/ec2/USD/current/ec2-ondemand-without-sec-sel/Asia%20Pacific%20%28Sydney%29/Linux/index.json),
[public IPv4 pricing](https://aws.amazon.com/vpc/pricing/),
[EBS storage billing](https://aws.amazon.com/ebs/pricing/).
