FROM mitmproxy/mitmproxy:12.3.1
COPY addon.py /opt/dogfood/addon.py
USER mitmproxy
# connection_strategy=lazy: no upstream connection until the addon has asked the enforcer and pinned the
# resolved address. The default (eager) dials the CONNECT target first, before any decision, and then
# rejects the addon's address pin with RuntimeError on the open connection.
# rawtcp=false (24 Nov review): non-HTTP bytes inside a CONNECT are not relayed as raw TCP; the addon's
# next_layer hook also refuses TCP, UDP, DNS and raw QUIC layers, so only decided HTTP requests leave.
ENTRYPOINT ["mitmdump", "--set", "confdir=/home/mitmproxy/.mitmproxy", "--set", "block_global=false", "--set", "connection_strategy=lazy", "--set", "rawtcp=false", "-s", "/opt/dogfood/addon.py", "--listen-host", "0.0.0.0", "--listen-port", "8080"]
