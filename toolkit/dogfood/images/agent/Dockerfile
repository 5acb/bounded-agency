FROM node:22-bookworm-slim
ARG OPENCODE_ARCH=arm64
ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-cryptography git ca-certificates curl && rm -rf /var/lib/apt/lists/* \
 && npm install --global @openai/codex@0.166.0 \
 && case "$(dpkg --print-architecture)" in arm64) OC_ARCH=arm64 ;; amd64) OC_ARCH=x64 ;; *) echo "unsupported arch" >&2; exit 1 ;; esac \
 && OPENCODE_META="https://registry.npmjs.org/@opencode%2fcli-linux-${OC_ARCH}/2.2.5" \
 && OPENCODE_TARBALL="https://registry.npmjs.org/@opencode/cli-linux-${OC_ARCH}/-/cli-linux-${OC_ARCH}-2.2.5.tgz" \
 && curl -fsSL "$OPENCODE_META" -o /tmp/opencode-package.json \
 && curl -fsSL "$OPENCODE_TARBALL" -o /tmp/opencode-package.tgz \
 && python3 -c 'import base64,hashlib,json; m=json.load(open("/tmp/opencode-package.json")); assert m["version"] == "2.2.5"; integrity=m["dist"]["integrity"]; alg, digest=integrity.split("-",1); assert alg == "sha512"; actual=base64.b64encode(hashlib.sha512(open("/tmp/opencode-package.tgz","rb").read()).digest()).decode(); assert actual == digest, "OpenCode package integrity mismatch"' \
 && mkdir /tmp/opencode-package \
 && tar -xzf /tmp/opencode-package.tgz -C /tmp/opencode-package \
 && install -m 0755 /tmp/opencode-package/package/bin/opencode /usr/local/bin/opencode \
 && rm -rf /tmp/opencode-package /tmp/opencode-package.json /tmp/opencode-package.tgz
ENV HOME=/home/node \
    NODE_EXTRA_CA_CERTS=/run/mitmproxy/mitmproxy-ca-cert.pem \
    SSL_CERT_FILE=/run/mitmproxy/mitmproxy-ca-cert.pem \
    REQUESTS_CA_BUNDLE=/run/mitmproxy/mitmproxy-ca-cert.pem
USER node
# Owned by node so the per-run volumes mounted here start writable (see container.render_agent_run).
RUN mkdir -p /home/node/.codex /home/node/.local/share/opencode /home/node/.local/state \
    /home/node/.config/opencode /home/node/.cache /home/node/.npm /home/node/.bun
WORKDIR /home/node
CMD ["sleep", "infinity"]
