# Hybrid HTTPS with nginx

Give compatible browsers and apps post-quantum key agreement on their first HTTPS connection. This guide uses TLS 1.3 with **X25519MLKEM768** and keeps classical key agreement available for older clients.

![Two ways to establish HTTPS session keys. Classical uses X25519. Hybrid combines X25519 with ML-KEM-768 to protect recorded traffic against future quantum attacks.](diagram/https-key-agreement.png)

[Editable diagram](diagram/https-key-agreement.svg) · [Deployment example](case-study.md)

## Why prepare now?

In its December 2, 2026 guidance for U.S. National Security Systems, NSA wrote, “Adversaries are already collecting encrypted information to decrypt once the capabilities become available.” [NSA statement](https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/)

Consider a medical record sent over HTTPS today. Someone could save the encrypted exchange and try to read it years later, while the record is still sensitive. NIST has encouraged administrators to begin adopting its finalized post-quantum standards, including ML-KEM, because migration takes time. [NIST guidance](https://www.nist.gov/news-events/news/2024/08/nist-releases-first-3-finalized-post-quantum-encryption-standards)

## How it works

The browser and server agree on a secret during the TLS handshake. With X25519MLKEM768, each side combines the secret from X25519 with a second secret from ML-KEM-768. TLS derives session keys from the combined result. If a future quantum computer breaks X25519, ML-KEM-768 can still protect recorded traffic. If a weakness is found in ML-KEM-768, X25519 still provides classical protection. [IETF hybrid handshake specification, §4](https://datatracker.ietf.org/doc/html/rfc10024#section-4) · [NIST ML-KEM standard](https://csrc.nist.gov/pubs/fips/203/final)

Offering X25519 on its own lets older clients connect. A hybrid-capable client uses both methods in a single handshake. [IETF rationale for hybrid key agreement](https://datatracker.ietf.org/doc/html/rfc9954#section-1.2)

The browser uses the server’s certificate and signature to verify its identity. Symmetric encryption protects the requests and replies. [TLS 1.3 protocol overview](https://datatracker.ietf.org/doc/html/rfc9846#section-2)

## What about post-quantum signatures?

A TLS 1.3 connection can negotiate **X25519MLKEM768** and still authenticate the server with **ECDSA**. In the handshake output, `Negotiated TLS1.3 group` tells you how the peers established session keys. `Signature type` tells you how the server proved possession of its certificate’s private key. The client also validates the certificate chain and hostname. [TLS 1.3 CertificateVerify](https://datatracker.ietf.org/doc/html/rfc9846#section-4.4.3)

Signatures also protect software before nginx ever serves it. A deployment service can verify that a trusted publisher approved the exact build for staging and reject a changed file before installation. The companion guide shows how to implement this with **ML-DSA** or **SLH-DSA**, and how to test an **ML-DSA certificate** on a private nginx listener. [Post-quantum signatures in practice](https://github.com/heyfoz/post-quantum-signatures-guide) · [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) · [NIST FIPS 205](https://csrc.nist.gov/pubs/fips/205/final)

## Enable it on an existing HTTPS server

1. **Find the service that accepts the browser’s TLS connection.** If a CDN or load balancer terminates HTTPS, enable hybrid key agreement there. The steps below apply when nginx handles that connection.
2. **Check the TLS library nginx loads.** Use an nginx package with an OpenSSL 3.5 or later runtime that supports X25519MLKEM768. Run `nginx -V` in the service environment to inspect the build and runtime versions. If you replace a shared library, start a new nginx master process to load it. [NGINX installation and platform guide](https://blog.nginx.org/blog/pqc-nginx)
3. **Apply the two TLS settings in staging.** Update the existing directives in the nginx `http` block, or include the example there once. Check individual HTTPS sites and their includes for a group list that overrides `auto`. The example enables TLS 1.2 for older clients. Sites with a TLS 1.3-only policy can keep that policy. [Example settings](examples/hybrid-tls.conf) · [nginx SSL module](https://nginx.org/en/docs/http/ngx_http_ssl_module.html#ssl_ecdh_curve)

   ```nginx
   ssl_protocols TLSv1.2 TLSv1.3;
   ssl_ecdh_curve auto;
   ```

4. **Test the configuration and the handshake.** Run `nginx -t` before applying the change. For a configuration-only change, reload nginx using your service manager. Run the checks below against the staging hostname, then repeat for each public hostname after deployment.

## Verify a hostname

Run this from a client with Python 3.8+ and the OpenSSL 3.5+ CLI on its path. Replace `example.com` with your server’s DNS name. For a staging listener on another port, append `--port 8443`.

```sh
./verify.py example.com
```

The checker opens two fresh TCP connections, verifies the certificate chain and hostname on each, and prints the selected group. A passing result looks like this.

```text
PASS  Hybrid preferred   TLS 1.3  X25519MLKEM768  (certificate verified)
PASS  Classical client   TLS 1.3  X25519          (certificate verified)
```

The first connection offers both methods. If it selects X25519, the server accepted HTTPS but the hybrid check fails. The second connection offers only X25519. The command exits successfully only when both checks pass. OpenSSL uses its configured trust store. For a private test CA, set `SSL_CERT_FILE` to its PEM bundle. [OpenSSL client reference](https://docs.openssl.org/3.5/man1/openssl-s_client/)
