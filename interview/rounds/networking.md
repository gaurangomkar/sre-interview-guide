# Networking round

Sometimes its own round (Apple has had a dedicated SRE/networking interview, [Blind](https://www.teamblind.com/post/apple-sre-interview-experience-offer-uwt0l2vp)), more often mixed into troubleshooting or the screen.

## Questions that keep coming up

- What happens when you type a URL into the browser? (Cloudflare, Dec 2025, [Jointaro](https://www.jointaro.com/interviews/companies/cloudflare/experiences/sre-engineer-san-francisco-california-december-10-2025-accepted-offer-positive-9bc458d3/))
- How does SSH work end to end? How does `curl` work? (LinkedIn, [Glassdoor](https://www.glassdoor.ca/Interview/LinkedIn-Site-Reliability-Engineer-Interview-Questions-EI_IE34865.0,8_KO9,34.htm), [Jointaro](https://www.jointaro.com/interviews/companies/linkedin/experiences/senior-sre-india-march-11-2025-no-offer-positive-9680fd85/))
- TCP/IP, ARP, DNS resolution (LinkedIn).
- TCP vs UDP, DNS (Bloomberg screen).
- L4 vs L7 load balancing (Netflix recruiter screen, [Glassdoor](https://www.glassdoor.co.nz/Interview/Netflix-Site-Reliability-Engineer-Interview-Questions-EI_IE11891.0,7_KO8,33.htm)).
- Intermittent timeouts, TLS handshake behaviour, file-descriptor limits (PayPal, from a LinkedIn post by Divya N).
- AWS networking: VPC peering across regions, transit gateways, load balancer and HTTP error debugging (Workday Dublin, [Jointaro](https://www.jointaro.com/interviews/companies/workday/experiences/senior-site-reliability-engineer-dublin-dublin-may-1-2023-declined-offer-neutral-bd238833/)).

## How to answer "what happens when you type a URL"

Go layer by layer and stop to let the interviewer steer:

1. Browser parses the URL, checks HSTS and its caches.
2. DNS: browser cache → OS resolver (`/etc/hosts`, `resolv.conf`) → recursive resolver → root → TLD → authoritative.
3. TCP handshake to the IP (via ARP for the gateway's MAC, routing, NAT).
4. TLS handshake with SNI, certificate validation.
5. HTTP request; maybe a CDN, a load balancer, a reverse proxy, then the app process (which `accept()`ed on a socket).
6. Response, rendering, keep-alive or close.

Then be ready for "what if step N fails" at any point.

## Prep

[Stage 0 networking](../../stages/stage-0-foundations/networking.md) and scenarios 7-10 and 13 in the [bank](../troubleshooting-scenarios.md).
