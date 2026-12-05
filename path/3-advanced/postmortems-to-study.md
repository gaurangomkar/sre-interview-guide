# Postmortems to study

Reading other people's outages is the cheapest experience you'll get. For each one, write down: the trigger, why it spread, how it was detected, how it was mitigated, how long each step took, and what you'd have done differently.

## A starter set

| Incident | Why read it |
|---|---|
| [Cloudflare, 2 July 2019](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/) | One regex in a WAF rule pegged CPU worldwide. Global config pushes, the value of staged rollout. |
| [AWS S3 us-east-1, Feb 2017](https://aws.amazon.com/message/41926/) | A mistyped command removed more capacity than intended; restarting took hours because it had never been done at that scale. |
| [AWS us-east-1, Dec 2021](https://aws.amazon.com/message/12721/) | Automated scaling triggered congestion on an internal network; monitoring was affected too. |
| [Facebook, 4 Oct 2021](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/) | A backbone maintenance command disconnected the datacenters; DNS withdrew itself; out-of-band access was hard. |
| [GitHub, 21 Oct 2018](https://github.blog/news-insights/company-news/oct21-post-incident-analysis/) | A 43-second network partition led to a 24-hour degradation. Cross-region database failover and data consistency. |
| [Slack, 4 Jan 2021](https://slack.engineering/slacks-outage-on-january-4th-2021/) | Holiday-return traffic plus cloud network problems plus autoscaling. |

Read the originals; my one-line summaries are only there to help you pick.

## More

- [danluu/post-mortems](https://github.com/danluu/post-mortems): a big categorised list.
- [Cloudflare blog: post-mortem tag](https://blog.cloudflare.com/tag/post-mortem/).
- [AWS post-event summaries](https://aws.amazon.com/premiumsupport/technology/pes/).
- [upgundecha/howtheysre](https://github.com/upgundecha/howtheysre): how many companies run SRE, with links to their engineering posts.

## Lab

Pick two. Write a one-page review of each in your own words, and add one action item you think the authors missed. Bring one to interviews as a "tell me about an outage you found interesting" answer.
