# Deployment example

On December 3, 2026, all five hostnames in an nginx deployment negotiated **X25519MLKEM768 on the first TCP connection** when the client offered hybrid and classical key agreement. Fresh Chrome sessions confirmed the result over HTTP/2. The production HTTPS service used nginx 1.24.0 with OpenSSL 3.5.9.

| Check | Observed result |
| --- | --- |
| Certificate and older-client support | All five hostnames presented valid certificates and accepted classical TLS 1.3 with X25519 and TLS 1.2 with P-256. |
| Staging sign-in | During the TCP rehearsal, a fresh Chrome profile registered a passkey, signed out and signed back in to the same account over hybrid TLS. |
| Mobile networking | In an isolated test, an iOS 27 simulator used Apple’s URLSession to fetch an application health endpoint over hybrid TLS 1.3. |
| Staging HTTP/3 | Staging also negotiated the hybrid group over QUIC on UDP port 443. |
| Restart impact | The website and API monitors each recorded one failed TLS connection in the same sampling interval. The other 114 samples succeeded. |

The server’s certificate continued to authenticate its identity. The upgrade added quantum-resistant key agreement to connections from compatible clients. [Hybrid TLS specification](https://datatracker.ietf.org/doc/html/rfc10024)
