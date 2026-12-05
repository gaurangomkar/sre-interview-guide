# Lab 05: TLS certificate expiry

**Runs on:** docker compose. **Time:** 30 minutes. **Practises:** reading TLS errors, inspecting a served certificate, renewing with an internal CA, reloading the server.

## The story

An internal client started failing overnight with TLS errors. Nothing was deployed. You have the lab CA's key, so you can issue a new certificate.

## Start

```bash
./setup.sh
docker compose logs -f client
```

## Symptoms

- `FAIL: curl: (60) SSL certificate problem: certificate has expired`

## Your task

1. Confirm which certificate is being served and when it expired, from the client side.
2. Issue a new one and get the client working.
3. Run `./check.sh`. It checks the client call and that the served cert has at least 7 days left.

<details>
<summary>Hint 1</summary>

The `tools` service has openssl. Ask the server what it's serving:

```bash
docker compose run --rm tools
# inside:
echo | openssl s_client -connect web:443 -servername web 2>/dev/null | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
```

</details>

<details>
<summary>Hint 2</summary>

`make-certs.sh` wraps the openssl commands. Read it before you use it. Then, after you've written a new `certs/server.crt`, check the client logs again. Is it fixed? If not, what is nginx still holding in memory?

</details>

<details>
<summary>Solution</summary>

`s_client` shows `notAfter=Dec  1 00:00:00 2025 GMT` on the cert nginx is serving, issued by "SRE Labs CA" for `DNS:web`.

1. Issue a new cert from the same CA, with the same SAN, valid from now: `./make-certs.sh server-days 90`.
2. The client keeps failing. nginx reads certificates at startup and on reload, not on every connection, so it's still serving the old one from memory.
3. Reload nginx: `docker compose exec web nginx -s reload`. The client goes green on its next call.

`./solution.sh` does steps 1 and 3.

Things that commonly go wrong during a real renewal:

- **The SAN is missing.** Modern clients ignore the CN. Without `subjectAltName=DNS:web` you swap "expired" for `no alternative certificate subject name matches target host name`.
- **The chain is missing.** The server must send its intermediates. Check the `Certificate chain` section of `s_client` output.
- **Some servers never reloaded.** One pod or node out of ten still serving the old cert gives "1 in 10 requests fails" bugs.

What would have caught it: monitoring the served cert's expiry (the Prometheus [blackbox exporter](https://github.com/prometheus/blackbox_exporter) exposes `probe_ssl_earliest_cert_expiry`), alerting at 21 days and again at 7, and automating renewal (ACME / cert-manager) so humans aren't part of the loop.

This matters more every year. Under CA/Browser Forum ballot SC-081, the maximum lifetime of a public TLS certificate drops from 398 days in steps starting in March 2026, down to 47 days by March 2029 ([CA/B Forum](https://cabforum.org/2025/04/11/ballot-sc081v3-introduce-schedule-of-reducing-validity-and-data-reuse-periods/)). Let's Encrypt is moving from 90-day to 45-day certificates by 2028 ([Let's Encrypt](https://letsencrypt.org/2025/12/02/from-90-to-45/)). At those lifetimes, manual renewal stops being an option.

</details>

## Cleanup

```bash
./cleanup.sh
```

## Take it further

- Issue a cert without the SAN and see the exact error you get.
- Issue a cert that isn't valid yet (`./make-certs.sh server <future date> <later date>`). That's what clock skew looks like.
- Related scenario: [intermittent timeouts and TLS handshake failures](../../interview/troubleshooting-scenarios.md#8-intermittent-timeouts-and-tls-handshake-failures).
