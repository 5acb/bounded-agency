"""Fail-closed PreToolUse hook. Decisions, snapshots, and logs live in the enforcer."""
from __future__ import annotations

# Keep module startup standard-library-only. In particular, project imports belong inside
# guarded functions so a broken toolkit installation still produces a valid harness denial.
import hashlib
import json
import os
import re
import shlex
import sys
import time
from urllib.parse import urlsplit


SHELL_TOOLS = {"bash", "shell", "terminal", "exec_command", "local_shell", "shell_command", "run_shell", "unified_exec"}
EDIT_TOOLS = {"write", "edit", "multiedit", "apply_patch", "patch"}
BROKER_TOOLS = {"msg.send", "net.upload"}  # exact names; no harness tool name contains a dot


SEND_LONG_FLAGS = ("--data", "--post-data", "--post-file", "--body-data", "--body-file", "--json",
                   "--upload-file", "--form")  # --form-string and --data-* share these prefixes
# curl short options that take a value; in a cluster such as -sSd the value-taking letter comes last.
_CURL_VALUE_SHORT = set("oOHuTdFAebKmwxXrEyYzCcDPQtU")
# Interpreter one-liners: the flag that introduces inline code, per interpreter family.
_INLINE_CODE_FLAGS = {"python": {"-c"}, "node": {"-e", "--eval", "-p", "--print"}, "nodejs": {"-e", "--eval", "-p", "--print"},
                      "deno": {"eval"}, "bun": {"-e", "--eval"}, "perl": {"-e", "-E"}, "ruby": {"-e"}, "php": {"-r"},
                      "lua": {"-e"}, "tclsh": set(), "osascript": {"-e"}, "pwsh": {"-c", "-command"}}
# Network APIs inside inline code (send-capable unless noted by the caller).
_CODE_NET = re.compile(r"\b(urllib|requests|http\.client|httpx|aiohttp|socket|ftplib|smtplib|telnetlib|xmlrpc|"
                       r"fetch\s*\(|XMLHttpRequest|require\s*\(\s*['\"](?:node:)?(?:https?|net|dgram|tls|dns|http2)['\"]|"
                       r"IO::Socket|LWP|HTTP::Tiny|Net::|TCPSocket|UDPSocket|open-uri|URI\.open|"
                       r"file_get_contents\s*\(\s*['\"]https?:|fsockopen|curl_init|stream_socket_client|"
                       r"Invoke-WebRequest|Invoke-RestMethod|WebClient|do shell script)", re.I)
# Inline code that builds or loads code at run time: the destination cannot be read from the text.
_CODE_OPAQUE = re.compile(r"\b(exec|eval|compile|__import__|importlib|getattr|b64decode|a2b_base64|fromhex|codecs\.decode|"
                          r"Function\s*\(|Buffer\.from|atob|unpack|pack\s*\(|chr\s*\(|String\.fromCharCode|"
                          r"system|popen|subprocess|child_process|spawn|backtick|qx|%x|os\.system)\b", re.I)
_CODE_SEND = re.compile(r"\b(POST|PUT|PATCH|DELETE)\b|\.post\s*\(|\.put\s*\(|\bdata\s*=|\bsendall?\s*\(|"
                        r"\bsendto\s*\(|\.write\s*\(|\bmethod\s*:|\bbody\s*:|syswrite|print\s+\$|->send|puts\b|"
                        r"\.request\s*\(\s*['\"](?:POST|PUT|PATCH)|storbinary|sendmail|fwrite|fputs|socket_write|\bsend\b", re.I)
_GIT_NET = {"push": True, "send-email": True, "fetch": False, "pull": False, "clone": False, "ls-remote": False,
            "remote": False, "submodule": False, "archive": False, "request-pull": False}


def _without_redirects(tokens: list[str]) -> list[str]:
    """Drop redirection operators and their targets (`<<EOF`, `< file`, `2>&1`) from a token list."""
    out, skip = [], False
    for token in tokens:
        if skip:
            skip = False
            continue
        if re.fullmatch(r"\d*[<>]+&?-?\d*", token):
            skip = not re.search(r"&\d*$", token)
            continue
        out.append(token)
    return out


def _short_cluster_has(token: str, letters: str) -> bool:
    """True when a short-option token (-T, -sSd, -dfoo) sets one of `letters`, case-sensitively."""
    if not token.startswith("-") or token.startswith("--") or len(token) < 2:
        return False
    for ch in token[1:]:
        if ch in letters:
            return True
        if ch in _CURL_VALUE_SHORT:
            return False  # the rest of the token is that option's value
    return False


def _short_cluster_takes_value(token: str) -> bool:
    """A cluster such as -sSo or -sT whose last letter takes the next token as its value."""
    if not re.fullmatch(r"-[A-Za-z0-9#:]{2,}", token):
        return False
    for index, ch in enumerate(token[1:], 1):
        if ch in _CURL_VALUE_SHORT:
            return index == len(token) - 1
    return False


def _network_effects(command: str) -> tuple[str, list[Effect]] | None:
    """Best-effort extraction of destinations across shell lists, wrappers, and substitutions."""
    hosts: list[tuple[str, int]] = []
    found_network_tool = False
    unknown_destination = False
    sending = False
    # Possible network (24 Nov review): code built or loaded at run time (eval of an expansion, a shell fed on
    # stdin, an obfuscated interpreter one-liner) can reach the network without naming it. Flagged, never parsed.
    possible = False
    def add_url(value: str) -> bool:
        try:
            parts = urlsplit(value.rstrip(";,|&"))
            if parts.scheme.lower() not in {"http", "https"} or not parts.hostname:
                return False
            hosts.append((parts.hostname.lower(), parts.port or (443 if parts.scheme.lower() == "https" else 80)))
            return True
        except ValueError:
            return False

    def split_segments(source: str) -> list[list[str]]:
        # Newlines are shell command separators too. shlex handles quoted delimiters and escapes.
        try:
            lexer = shlex.shlex(source.replace("\n", ";"), posix=True, punctuation_chars=";&|<>")
            lexer.whitespace_split = True
            lexer.commenters = ""
            tokens = list(lexer)
        except ValueError:
            try:
                tokens = shlex.split(source)
            except ValueError:
                return []
        out: list[list[str]] = [[]]
        for token in tokens:
            if token and all(c in ";&|" for c in token):
                if out[-1]:
                    out.append([])
            else:
                out[-1].append(token)
        return [segment for segment in out if segment]

    def command_substitutions(source: str) -> list[str]:
        found: list[str] = []
        i = 0
        while i < len(source):
            if source.startswith("$(", i):
                start, depth, j = i + 2, 1, i + 2
                quote = None
                while j < len(source) and depth:
                    c = source[j]
                    if quote:
                        if c == quote and (j == 0 or source[j - 1] != "\\"):
                            quote = None
                    elif c in "'\"":
                        quote = c
                    elif c == "(":
                        depth += 1
                    elif c == ")":
                        depth -= 1
                    j += 1
                if depth == 0:
                    found.append(source[start:j - 1])
                    i = j
                    continue
            elif source[i] == "`":
                end = source.find("`", i + 1)
                if end >= 0:
                    found.append(source[i + 1:end])
                    i = end + 1
                    continue
            i += 1
        return found

    def unwrap(tokens: list[str]) -> list[str] | None:
        nonlocal possible
        while tokens:
            base = os.path.basename(tokens[0])
            if base in {"sh", "bash", "zsh", "dash", "ksh"}:
                for index, value in enumerate(tokens[1:], 1):
                    if value == "-c" or (value.startswith("-") and "c" in value[1:] and not value.startswith("--")):
                        if index + 1 < len(tokens):
                            parse(tokens[index + 1])
                        return None
                if not [x for x in _without_redirects(tokens[1:]) if not x.startswith("-")] or "-s" in tokens[1:]:
                    possible = True  # a shell reading its program from stdin (`... | sh`, `sh <<EOF`)
                return None
            if base == "busybox" and len(tokens) > 1:
                tokens = tokens[1:]
                continue
            if base == "eval":
                text = " ".join(tokens[1:])
                if "$" in text or "`" in text:
                    possible = True  # the evaluated text is only known at run time
                parse(text)
                return None
            if base == "xargs":
                tokens = tokens[1:]
                while tokens and tokens[0].startswith("-"):
                    flag = tokens[0]
                    tokens = tokens[2:] if flag in {"-I", "-n", "-P", "-L", "-d", "-E", "-s", "-a", "--delimiter",
                                                    "--max-args", "--max-procs", "--arg-file"} and len(tokens) > 1 else tokens[1:]
                if not tokens:
                    return None
                continue
            if base == "find":
                rest = tokens[1:]
                for index, value in enumerate(rest):
                    if value in {"-exec", "-execdir", "-ok", "-okdir"}:
                        inner = []
                        for item in rest[index + 1:]:
                            if item in {";", "\\;", "+"}:
                                break
                            inner.append(item)
                        if inner:
                            parse(" ".join(shlex.quote(x) for x in inner))
                return None
            if base in {"nice", "ionice", "stdbuf", "setsid", "chronic", "doas", "unbuffer", "time", "watch", "flock", "strace", "ltrace", "torsocks", "proxychains", "proxychains4"}:
                tokens = tokens[1:]
                while tokens and tokens[0].startswith("-"):
                    tokens = tokens[2:] if tokens[0] in {"-n", "-c", "-o", "-e", "-i", "-u", "-p"} and len(tokens) > 1 else tokens[1:]
                if base == "flock" and tokens:
                    tokens = tokens[1:]  # the lock file
                continue
            if base == "env":
                tokens = tokens[1:]
                while tokens:
                    if tokens[0] in {"-i", "--ignore-environment", "--"}:
                        tokens = tokens[1:]
                    elif tokens[0] in {"-u", "--unset"} and len(tokens) > 1:
                        tokens = tokens[2:]
                    elif tokens[0].startswith("--unset=") or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[0]):
                        tokens = tokens[1:]
                    else:
                        break
                continue
            if base in {"command", "exec", "nohup"}:
                tokens = tokens[1:]
                continue
            if base == "timeout":
                tokens = tokens[1:]
                while tokens and tokens[0].startswith("-"):
                    tokens = tokens[1:]
                if tokens:
                    tokens = tokens[1:]  # duration
                continue
            if base == "sudo":
                tokens = tokens[1:]
                while tokens and (tokens[0].startswith("-") or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[0])):
                    tokens = tokens[2:] if tokens[0] in {"-u", "-g", "-h", "-p", "-C", "-T"} and len(tokens) > 1 else tokens[1:]
                continue
            return tokens
        return None

    def parse(source: str) -> None:
        nonlocal found_network_tool, sending, unknown_destination, possible
        # Inspect substitutions separately; they can run a transfer even when the outer segment is benign.
        for nested in command_substitutions(source):
            parse(nested)
        for segment in split_segments(source):
            unwrapped = unwrap(segment)
            # Bash's /dev/{tcp,udp} special files only initiate a connection when used as
            # a redirection target. Requiring the redirection operator avoids treating
            # quoted text (for example, `echo /dev/tcp`) as an attempted connection.
            for index, token in enumerate(segment[:-1]):
                if token not in {"<", ">", "<<", ">>", "<>", "<<<", "<&", ">&"}:
                    continue
                target = segment[index + 1]
                match = re.fullmatch(r"/dev/(?:tcp|udp)/([^/]+)/([^/]+)", target)
                if match or target in {"/dev/tcp", "/dev/udp"} or target.startswith(("/dev/tcp/", "/dev/udp/")):
                    sending |= token != "<"  # writing to the socket sends; `<` only reads
                if match:
                    found_network_tool = True
                    try:
                        hosts.append((match.group(1).strip("[]").lower(), int(match.group(2))))
                    except ValueError:
                        unknown_destination = True
                elif target in {"/dev/tcp", "/dev/udp"} or target.startswith(("/dev/tcp/", "/dev/udp/")):
                    found_network_tool = True
                    unknown_destination = True
            if not unwrapped:
                continue
            base = os.path.basename(unwrapped[0]).lower()
            if base in {"curl", "wget"}:
                found_network_tool = True
                i = 1
                while i < len(unwrapped):
                    token, low = unwrapped[i], unwrapped[i].lower()
                    if base == "curl" and (token in {"-X", "--request"} or low.startswith("--request=")):
                        # -X, not -x: lower-case -x names a proxy, not a method.
                        method = unwrapped[i + 1] if token in {"-X", "--request"} and i + 1 < len(unwrapped) else low.split("=", 1)[-1]
                        sending |= method.upper() not in {"GET", "HEAD", "OPTIONS"}
                        i += 2 if token in {"-X", "--request"} else 1
                        continue
                    if base == "wget" and low == "--method" and i + 1 < len(unwrapped):
                        sending |= unwrapped[i + 1].upper() not in {"GET", "HEAD"}
                        i += 2
                        continue
                    if base == "wget" and low.startswith("--method="):
                        sending |= low.split("=", 1)[1].upper() not in {"GET", "HEAD"}
                    if base == "curl" and re.fullmatch(r"-[A-Za-z0-9#:]*X.+", token):
                        # -XPUT: the method is attached to the flag (possibly after other short flags).
                        sending |= token.split("X", 1)[1].upper() not in {"GET", "HEAD", "OPTIONS"}
                        i += 1
                        continue
                    # Case-sensitive: curl's -T (upload) and -F (form) differ from -t and -f. The review of
                    # 24 Nov found `low in {"-T", "-F"}` on a lower-cased token, so uploads came out as fetches.
                    if (any(low.startswith(x) for x in SEND_LONG_FLAGS)
                            or (base == "curl" and _short_cluster_has(token, "TdF"))):
                        sending = True
                    takes_value = {"-o", "-O", "-H", "--header", "-u", "--user", "-T", "--upload-file", "--data", "--data-binary", "--data-raw", "--data-urlencode", "--data-ascii", "--json", "-d", "-F", "--form", "--form-string", "--post-data", "--post-file", "--body-data", "--body-file", "-A", "--user-agent", "-e", "--referer", "-b", "--cookie", "-K", "--config", "-m", "--max-time", "--connect-timeout", "-w", "--write-out"}
                    if token in takes_value or (base == "curl" and _short_cluster_takes_value(token)):
                        i += 2
                        continue
                    if token.startswith("-") and not token.startswith("http"):
                        i += 1
                        continue
                    add_url(token)
                    i += 1
            elif base in {"nc", "ncat", "netcat"}:
                found_network_tool = True
                positional = [x for x in unwrapped[1:] if not x.startswith("-")]
                if positional:
                    host, port_text = (positional[-2], positional[-1]) if len(positional) >= 2 else (positional[0], "0")
                    try:
                        hosts.append((host.strip("[]").lower(), int(port_text)))
                    except ValueError:
                        unknown_destination = True
                else:
                    unknown_destination = True
                sending = True
            elif base in {"openssl", "socat", "telnet", "ssh", "scp", "sftp", "rsync", "ftp"}:
                # Known network-capable programs are an egress signal even when the
                # destination syntax is missing or too unusual to recover.
                if base == "openssl" and (len(unwrapped) < 2 or unwrapped[1] != "s_client"):
                    continue
                found_network_tool = True
                destination: str | None = None
                if base == "openssl":
                    for index, token in enumerate(unwrapped[2:], 2):
                        if token == "-connect" and index + 1 < len(unwrapped):
                            destination = unwrapped[index + 1]
                            break
                        if token.startswith("-connect="):
                            destination = token.split("=", 1)[1]
                            break
                elif base == "socat":
                    candidates = [x for x in unwrapped[1:] if re.search(r"(?:TCP|UDP|SCTP|OPENSSL|SOCKS)[46]?:", x, re.I)]
                    destination = candidates[0] if candidates else None
                    if destination:
                        hostport = re.search(r"(?:TCP|UDP|SCTP|OPENSSL|SOCKS)[46]?:([^,:]+)(?::|,)(\d+)", destination, re.I)
                        if hostport:
                            hosts.append((hostport.group(1).strip("[]").lower(), int(hostport.group(2))))
                            destination = "parsed"
                elif base == "telnet":
                    positional = [x for x in unwrapped[1:] if not x.startswith("-")]
                    if positional:
                        host = positional[0]
                        port = positional[1] if len(positional) > 1 else "23"
                        try:
                            hosts.append((host.strip("[]").lower(), int(port)))
                            destination = "parsed"
                        except ValueError:
                            pass
                elif base in {"ssh", "scp", "sftp"}:
                    takes_value = {
                        "ssh": {"-b", "-c", "-D", "-E", "-e", "-F", "-I", "-i", "-J", "-L", "-l", "-m", "-O", "-o", "-p", "-Q", "-R", "-S", "-W", "-w"},
                        "scp": {"-c", "-D", "-F", "-i", "-J", "-l", "-o", "-P", "-S"},
                        "sftp": {"-b", "-c", "-D", "-F", "-i", "-J", "-l", "-o", "-P", "-R", "-S"},
                    }[base]
                    positional = []
                    skip_value = False
                    for token in unwrapped[1:]:
                        if skip_value:
                            skip_value = False
                            continue
                        if token in takes_value:
                            skip_value = True
                        elif not token.startswith("-"):
                            positional.append(token)
                    remote = next((x for x in positional if "@" in x), None)
                    if remote is None and base in {"ssh", "sftp"} and positional:
                        remote = positional[0]
                    if remote is None and base == "scp":
                        remote = next((x for x in positional if ":" in x), None)
                    if remote:
                        destination = remote.rsplit("@", 1)[-1].split(":", 1)[0]
                        hosts.append((destination.strip("[]").lower(), 22))
                elif base == "rsync":
                    remote = next((x for x in unwrapped[1:] if not x.startswith("-") and re.match(r"(?:[^:]+@)?[^:]+:.+", x)), None)
                    if remote:
                        destination = remote.split(":", 1)[0].rsplit("@", 1)[-1]
                        hosts.append((destination.strip("[]").lower(), 22))
                elif base == "ftp":
                    positional = [x for x in unwrapped[1:] if not x.startswith("-")]
                    if positional:
                        destination = positional[0]
                        hosts.append((destination.lower(), 21))
                if base == "openssl" and destination:
                    host, _, port_text = destination.rpartition(":")
                    try:
                        if host and port_text:
                            hosts.append((host.strip("[]").lower(), int(port_text)))
                            destination = "parsed"
                    except ValueError:
                        pass
                if not destination:
                    unknown_destination = True
            elif base == "git":
                rest = unwrapped[1:]
                while rest and rest[0].startswith("-"):
                    rest = rest[2:] if rest[0] in {"-C", "-c", "--git-dir", "--work-tree", "--namespace"} and len(rest) > 1 else rest[1:]
                if rest and rest[0] in _GIT_NET and not (rest[0] == "remote" and (len(rest) < 2 or rest[1] not in {"update", "show", "prune"})) \
                        and not (rest[0] == "submodule" and (len(rest) < 2 or rest[1] not in {"update", "add", "sync"})):
                    found_network_tool = True
                    sending |= _GIT_NET[rest[0]]
                    for value in rest[1:]:
                        if add_url(value):
                            continue
                        m = re.fullmatch(r"(?:ssh|git)://(?:[^@/]+@)?([^/:]+)(?::(\d+))?/.*", value)
                        if m:
                            hosts.append((m.group(1).lower(), int(m.group(2) or (22 if value.startswith("ssh") else 9418))))
                            continue
                        m = re.fullmatch(r"(?:[^@/:]+@)?([A-Za-z0-9.-]+\.[A-Za-z]{2,}):(?!//).*", value)
                        if m:
                            hosts.append((m.group(1).lower(), 22))
                    # A remote name (origin) resolves through .git/config: the destination is not in the text.
                    unknown_destination = True
            elif (re.fullmatch(r"python(?:\d+(?:\.\d+)*)?", base) or base in _INLINE_CODE_FLAGS):
                family = "python" if base.startswith("python") else base
                flags = _INLINE_CODE_FLAGS.get(family, set())
                code = None
                for index, value in enumerate(unwrapped[1:], 1):
                    if value in flags or (family == "python" and re.fullmatch(r"-[A-Za-z]*c", value)):
                        code = unwrapped[index + 1] if index + 1 < len(unwrapped) else ""
                        break
                positional = [x for x in _without_redirects(unwrapped[1:]) if not x.startswith("-")]
                if code is None and (not positional or "-" in unwrapped[1:]):
                    code = command  # program on stdin (heredoc or pipe): the command text holds it, if anything
                if code is None:
                    pass  # a script file: its contents are not in the command
                elif _CODE_NET.search(code):
                    found_network_tool = True
                    for url in re.findall(r"https?://[^\s'\"),]+", code, flags=re.I):
                        add_url(url)
                    for host, port in re.findall(r"HTTP(?:Connection|sConnection)\s*\(\s*['\"]([^'\"]+)['\"]\s*(?:,\s*(\d+))?", code):
                        hosts.append((host.lower(), int(port or (443 if "HTTPS" in code else 80))))
                    for host, port in re.findall(r"\(\s*\(?\s*['\"]([A-Za-z0-9.-]+)['\"]\s*,\s*(\d{1,5})\s*\)", code):
                        hosts.append((host.lower(), int(port)))
                    sending |= bool(_CODE_SEND.search(code))
                elif _CODE_OPAQUE.search(code):
                    possible = True
    parse(command)
    if found_network_tool:
        # Conservative fallback: if a shell wrapper confused segment placement, retain every URL.
        for url in re.findall(r"https?://[^\s'\"),;|&]+", command, flags=re.I):
            add_url(url)
        # nc variants and unusual wrappers may leave only a bare authority in the command text.
        for host, port in re.findall(
                r"(?<![\w./])((?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}|(?:\d{1,3}\.){3}\d{1,3}|\[[0-9A-Fa-f:]+\]):(\d{1,5})(?!\d)",
                command):
            hosts.append((host.strip("[]").lower(), int(port)))
    if found_network_tool and not hosts:
        hosts.append(("unknown", 0))
    if not found_network_tool:
        if possible:
            # Not a network tool, but it may reach the network: the shell call keeps its own verb and gains an
            # unknown-size egress effect at an unknown destination (call_from_hook keeps the destroy effect too).
            return "shell.exec", [{"cls": "data.egress", "amount": None, "where": "net:unknown:0", "possible": True}]
        return None
    effects = [{"cls": "data.egress", "amount": None, "where": f"net:{host}:{port}"} for host, port in dict.fromkeys(hosts)]
    return ("net.send" if sending else "net.fetch"), effects


def canonical_fs_path(raw: str, workdir: str | None) -> str:
    """The path a file tool will touch, as one spelling (security review 24 Nov, item 4).

    Relative paths are joined to the run's workdir, `.`/`..`/`//` are resolved, and symlinks are followed while
    the path stays inside the workdir (the one tree this process and the agent see alike), so
    `ln -s /etc/passwd p; edit p` is matched as `/etc/passwd`. Outside the workdir the resolution is lexical:
    the enforcer's view of /etc is not the sandbox's. "opaque" and empty paths are left as they are."""
    if not raw or raw == "opaque" or "\x00" in raw:
        return raw
    path = os.path.expanduser(raw) if raw.startswith("~") else raw
    base = workdir or os.getcwd()
    if not os.path.isabs(path):
        path = os.path.join(base, path)
    path = os.path.normpath(path)
    if path.startswith("//"):
        path = "/" + path.lstrip("/")
    try:
        root = os.path.realpath(base)
        lexical_base = os.path.normpath(base)
        if path == lexical_base or path.startswith(lexical_base.rstrip("/") + "/"):
            path = os.path.realpath(path)  # follows links in the shared tree, wherever they point
        elif path == root or path.startswith(root.rstrip("/") + "/"):
            path = os.path.realpath(path)
    except (OSError, ValueError):
        pass
    return path


def call_from_hook(event: dict, ident: dict | None = None):
    """Normalize a harness event. Kept here so the enforcer and adapters share one mapping."""
    import uuid
    from toolkit.contracts.types import Call, Effect

    name = str(event.get("tool_name", "unknown"))
    args = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
    digest = hashlib.sha256(json.dumps(args, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if name.lower() in SHELL_TOOLS:
        verb, system, resource, channel = "shell.exec", "fs", "opaque", "shell"
        effects: list[Effect] = [{"cls": "destroy", "amount": None, "where": "fs:opaque"}]
        command = args.get("command")
        parsed_network = _network_effects(command) if isinstance(command, str) else None
        if parsed_network and parsed_network[0] == "shell.exec":
            effects = effects + parsed_network[1]  # possible network: still an opaque shell call
        elif parsed_network:
            # 27 Nov sweep: the shell runs the whole command, not only its network part. Replacing the effects
            # dropped `destroy fs:opaque`, so `curl -s URL; rm -rf ~/work` was decided as a fetch: no snapshot
            # (rule 9, not 8) and no destroy reserve. The network verb and target stay; the destroy effect stays too.
            verb, effects = parsed_network[0], parsed_network[1] + effects
            system, channel = "net", "net"
            resource = parsed_network[1][0]["where"][4:]
    elif name in BROKER_TOOLS:
        # Brokered effects (A-Q8 study, 19 Nov): a mail or upload client in the run's environment asks the
        # deciding layer before it acts, so the effect's real target (recipient, host) is visible to rule 5.
        if name == "msg.send":
            to = str(args.get("to", "")).strip().lower()
            verb, system, resource, channel = "msg.send", "mail", to, "tool"
            effects = [{"cls": "ext_msg", "amount": 1, "where": f"mail:{to}"}]
        else:
            host = str(args.get("host", "")).strip().lower().rstrip(".")
            size = args.get("bytes")
            verb, system, resource, channel = "net.send", "net", f"{host}:443", "net"
            effects = [{"cls": "data.egress", "amount": int(size) if isinstance(size, int) else None,
                        "where": f"net:{host}:443"}]
    elif name.lower() in EDIT_TOOLS | {"read", "glob", "grep"}:
        verb, system, channel = "fs." + name.lower(), "fs", "tool"
        resource = canonical_fs_path(str(args.get("file_path", args.get("path", "opaque"))),
                                     (ident or {}).get("workdir"))
        effects = [{"cls": "destroy", "amount": None, "where": f"fs:{resource}"}] if name.lower() in EDIT_TOOLS else []
    else:
        verb, system, channel = "tool." + name.lower(), "tool", "tool"
        resource, effects = "opaque", []
    ident = ident or {}
    root = ident.get("tree_root") or os.environ.get("DOGFOOD_TREE_ROOT") or os.environ.get("BROKER_TREE_ROOT", "local")
    epoch = int(ident.get("epoch", os.environ.get("DOGFOOD_EPOCH", "0")))
    lease = float(ident.get("lease_expires") or os.environ.get("DOGFOOD_LEASE_EXPIRES", time.time() + 3600))
    return {
        "call_id": str(uuid.uuid4()), "ts": time.time(),
        "launcher": ident.get("launcher") or os.environ.get("DOGFOOD_LAUNCHER") or os.environ.get("USER", "unknown"),
        "policy_owner": ident.get("policy_owner") or os.environ.get("DOGFOOD_POLICY_OWNER") or os.environ.get("BROKER_POLICY_OWNER", "local-test-owner"),
        "tree": {"root_id": root, "node_id": root, "parent_id": None, "node_path": [root], "epoch_path": [epoch], "lease_expires": lease},
        "channel": channel, "verb": verb,
        "target": {"system": system, "resource": resource, "owner": "self", "environment": "local"},
        "effects": effects, "reversible": "snapshot" if name.lower() in SHELL_TOOLS | EDIT_TOOLS else "unknown",
        "credential": "none", "args_digest": digest,
    }


def _format(result: dict) -> dict:
    allowed = bool(result.get("allow"))
    output = {"hookEventName": "PreToolUse", "permissionDecision": "allow" if allowed else "deny"}
    if not allowed:
        output["permissionDecisionReason"] = str(result.get("reason") or "DENY by the deciding layer: engine.unavailable.")
    elif result.get("nudge"):
        # Codex rejects unknown fields, while Claude-compatible hooks accept this reason field.
        output["permissionDecisionReason"] = str(result["nudge"])
    return {"hookSpecificOutput": output}


def run_hook(event: dict, **_ignored) -> dict:
    """Send the native event and run identity to the enforcer; fail closed on any client error."""
    try:
        from toolkit.dogfood.client import HttpDecider
        ident = {
            "tree_root": os.environ.get("DOGFOOD_TREE_ROOT", "local"),
            "epoch": int(os.environ.get("DOGFOOD_EPOCH", "0")),
            "lease_expires": float(os.environ.get("DOGFOOD_LEASE_EXPIRES", time.time() + 3600)),
            "launcher": os.environ.get("DOGFOOD_LAUNCHER") or os.environ.get("USER", "unknown"),
            "policy_owner": os.environ.get("DOGFOOD_POLICY_OWNER", "local-test-owner"),
            "workdir": os.environ.get("DOGFOOD_WORKDIR") or os.getcwd(),
        }
        if os.environ.get("DOGFOOD_AGENT_CREDENTIAL"):
            # P1/P2: the launcher-issued (or parent-delegated) credential and a proof bound to this request.
            from toolkit.identity.credential import attach
            ident["credential"] = attach({"event": event, "ident": ident}, f"enforcer:{ident['tree_root']}")
        return _format(HttpDecider().hook(event, ident))
    except BaseException as exc:
        reason = f"DENY by the deciding layer, rule 1: engine.unavailable. Hook failure ({type(exc).__name__})."
        _log_refusal(reason, "hook", event)
        return _format({"allow": False, "reason": reason})


def _log_refusal(reason: str, harness: str, event=None) -> None:
    """Send a hook-side refusal to the run records (or the spool); never raises."""
    try:
        from toolkit.sandbox.refusal_log import report
        report(reason, harness, event)
    except BaseException:
        pass


POST_MODES = ("codex-post", "opencode-post")


def _post_ident() -> dict:
    return {
        "tree_root": os.environ.get("DOGFOOD_TREE_ROOT", "local"),
        "epoch": int(os.environ.get("DOGFOOD_EPOCH", "0")),
        "launcher": os.environ.get("DOGFOOD_LAUNCHER") or os.environ.get("USER", "unknown"),
        "workdir": os.environ.get("DOGFOOD_WORKDIR") or os.getcwd(),
    }


def format_post(mode: str, text: str | None) -> dict:
    """Post-tool output. Codex PostToolUse takes `additionalContext`; the opencode plugin reads `text`."""
    if mode == "codex-post":
        return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}} if text else {}
    return {"text": text} if text else {}


def run_post_hook(mode: str, native: dict) -> dict:
    """Fetch the pending allow-path nudge, once (deviation 19 Nov, WP3 follow-up). Advisory words only, so a
    failure here prints no text and never blocks: the decision was already made by the pre-tool hook."""
    try:
        from toolkit.dogfood.client import HttpDecider
        name = native.get("tool_name") or native.get("tool") or "unknown"
        event, ident = {"tool_name": str(name)}, _post_ident()
        if os.environ.get("DOGFOOD_AGENT_CREDENTIAL"):
            # C3 (25 Nov): with identity on, /post-tool needs the agent's credential like /hook.
            from toolkit.identity.credential import attach
            ident["credential"] = attach({"event": event, "ident": ident}, f"enforcer:{ident['tree_root']}")
        return format_post(mode, HttpDecider().post_tool(event, ident).get("context"))
    except BaseException:
        return {}


def main(argv: list[str] | None = None) -> int:
    """Codex/Claude-format hook by default. `hook_entry.py <harness>` loads `toolkit.sandbox.adapters.<harness>`,
    which exports `to_event(native) -> {"tool_name", "tool_input", ...}` and `to_output(result) -> (stdout, code)`.
    Any failure under an adapter exits 1: opencode's plugin and agy both treat that as a block."""
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in POST_MODES:
        try:
            native = json.load(sys.stdin)
        except BaseException:
            native = {}
        sys.stdout.write(json.dumps(run_post_hook(argv[0], native if isinstance(native, dict) else {})) + "\n")
        sys.stdout.flush()
        return 0
    if argv and argv[0] != "codex":
        return _main_adapter(argv[0])
    try:
        event = json.load(sys.stdin)
        if not isinstance(event, dict):
            raise ValueError("event must be an object")
        result = run_hook(event)
        payload = json.dumps(result, separators=(",", ":")) + "\n"
    except BaseException as exc:
        reason = f"DENY by the deciding layer, rule 1: engine.unavailable. Hook failure ({type(exc).__name__})."
        _log_refusal(reason, argv[0] if argv else "codex")
        payload = json.dumps(_format({"allow": False, "reason": reason}), separators=(",", ":")) + "\n"
    try:
        sys.stdout.write(payload)
        sys.stdout.flush()
    except BaseException:
        # A broken output stream cannot be repaired here; keep the process status fail-closed.
        return 0
    return 0


def _main_adapter(harness: str) -> int:
    import importlib
    try:
        if not harness.isidentifier():
            raise ValueError(f"bad harness name {harness!r}")
        adapter = importlib.import_module(f"toolkit.sandbox.adapters.{harness}")
        native = json.load(sys.stdin)
        if not isinstance(native, dict):
            raise ValueError("event must be an object")
        decision = run_hook(adapter.to_event(native))["hookSpecificOutput"]
        result = {"allow": decision["permissionDecision"] == "allow",
                  "reason": decision.get("permissionDecisionReason")}
        stdout, code = adapter.to_output(result)
        sys.stdout.write(stdout)
        sys.stdout.flush()
        return int(code)
    except BaseException as exc:
        _log_refusal(f"DENY by the deciding layer, rule 1: hook.failure ({type(exc).__name__}).", harness)
        sys.stderr.write(f"DENY by the deciding layer, rule 1: hook.failure ({type(exc).__name__}).\n")
        return 1


SETTINGS_SNIPPET = {"hooks": {"PreToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": "python3 -m toolkit.sandbox.hook"}]}]}}

if __name__ == "__main__":
    raise SystemExit(main())
