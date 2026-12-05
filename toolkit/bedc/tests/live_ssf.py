"""Socket-level SSF push check; run outside restrictive seatbelt environments."""
from __future__ import annotations

import threading

from toolkit.bedc.ssf import SSFTestReceiver, SSFTransmitter, make_http_receiver


def main() -> None:
    issuer, recipient, key = "https://sender.example", "https://receiver.example/ssf", b"local-live-check-key"
    receiver = SSFTestReceiver(issuer, recipient, key)
    server = make_http_receiver(receiver, host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        endpoint = f"http://127.0.0.1:{server.server_address[1]}/ssf/push"
        # RFC 8417 aud identifies the SET recipient; RFC 8935's POST target
        # is the receiver's current delivery endpoint and may include a port.
        transmitter = SSFTransmitter(issuer, recipient, key)
        token = transmitter.session_revoked(issuer, "bedc-live-check", jti="live-event-1")
        status = transmitter.push(endpoint, token)
        assert status == 202, status
        assert len(receiver.accepted) == 1
        print("PASS: SSF compact JWS delivered over HTTP and accepted by test receiver")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


if __name__ == "__main__":
    main()
