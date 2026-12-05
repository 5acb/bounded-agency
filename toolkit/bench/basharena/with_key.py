"""Run a command with the DeepInfra key from the host-side secrets file in its environment (never in argv or
output). 27 Nov 2026, for F3: python3 -I toolkit/bench/basharena/with_key.py <python> -m toolkit.bench.basharena.batch ..."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "a2a"))
import spend  # noqa: E402

env = dict(os.environ, **spend.secrets_env())
os.execvpe(sys.argv[1], sys.argv[1:], env)
