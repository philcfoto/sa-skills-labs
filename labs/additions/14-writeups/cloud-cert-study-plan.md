# Cloud architecture certification: 8-week plan (skill 22)

**Recommendation:** AWS Certified Solutions Architect – Associate (SAA-C03) first: it's the most requested cert in SA job specs, and labs 04 and 12 already exercise the core services. Google Professional Cloud Architect is the alternative if you're targeting GA4/BigQuery-heavy roles.

## Exam facts (check the official page before booking)
- 65 questions, 130 minutes, scaled pass mark 720/1000, US$150, valid three years.
- Four domains: **secure architectures (30%)**, **resilient (26%)**, **high-performing (24%)**, **cost-optimised (20%)**, all framed by the Well-Architected Framework.

## Plan: ~8 hours/week alongside the job search
| Week | Focus | Repo tie-in |
|---|---|---|
| 1 | IAM (policies, roles, least privilege), Organizations, KMS | Lab 04 IAM policies: explain every statement |
| 2 | VPC, subnets, NAT, endpoints, security groups vs NACLs | Add a VPC endpoint for S3 to lab 04 (design doc) |
| 3 | Compute: EC2, Auto Scaling, Lambda, containers (ECS/Fargate) | Lab 04 Lambdas; containerise lab 06 for Fargate |
| 4 | Storage + databases: S3 classes/lifecycle, EBS/EFS, RDS/Aurora, DynamoDB | Lab 04 S3 lifecycle; when DynamoDB vs Aurora |
| 5 | Decoupling: SQS, SNS, EventBridge, Kinesis/MSK; API Gateway | Labs 04 and 05: SQS+DLQ vs Kafka trade-offs |
| 6 | Resilience: multi-AZ, Route 53 policies, backups, DR strategies (RPO/RTO) | Write a DR section for lab 04 |
| 7 | Cost: pricing models, Savings Plans, S3 tiers, cost allocation tags | Cost estimate for lab 04 at 1M webhooks/day |
| 8 | Two full practice exams, review every wrong answer, book the exam | — |

## Rules that make it stick
- After each week, add one "**Production considerations**" paragraph to a lab README in AWS terms. That turns study into portfolio evidence.
- Keep a mistakes log; most misses are about reading the scenario (cheapest *vs* most resilient *vs* least operational effort).
- Pair the cert with the public portfolio: a cert alone carries less weight than one you can demo.
