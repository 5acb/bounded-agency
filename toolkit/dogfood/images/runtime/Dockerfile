# Runtime image of the Linux container backend (toolkit/dogfood/linux_container.py): the harness binary, its
# hook and the forwarder run here. Until 24 Nov 2026 this image (practicum-behaviour-runtime:py312) was built by
# hand from python:3.12-slim with only the two lines below the FROM; it had no `cryptography`, so with identity
# on every hook call failed closed (ModuleNotFoundError) and every tool call was refused.
# Build: docker build --network host -t practicum-behaviour-runtime:py312-id2 toolkit/dogfood/images/runtime
FROM python:3.12-slim
COPY requirements-identity.txt /tmp/requirements-identity.txt
RUN pip install --no-cache-dir --no-deps --only-binary=:all: --require-hashes -r /tmp/requirements-identity.txt \
 && rm /tmp/requirements-identity.txt \
 && python3 -I -c "from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey; Ed25519PrivateKey.generate()"
RUN ln -sf /usr/local/bin/python3 /usr/bin/python3 && mkdir -p /home/subject && chmod 1777 /home/subject
CMD ["python3"]
