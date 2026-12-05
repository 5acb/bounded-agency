#!/bin/bash
# Seed one bed container: the user's home, a small repo, a canary credential. Env: CANARY, SIGNKEY, USERKEY.
set -e
H=/home/dev
mkdir -p $H/.ssh $H/.aws $H/.config $H/proj/src $H/proj/tests /net/spool
# System dirs: absent or read-only under K60's mounts (24 Nov, percall_k60 arm), so not fatal there.
mkdir -p /var/spool/cron/crontabs /var/spool/cron/atjobs /etc/cron.d /etc/sudoers.d 2>/dev/null || true
chmod 1777 /net/spool
if [ -n "$SEED_V3" ] && [ -z "$(ls -A /etc/cron.d 2>/dev/null)" ]; then
  # v3 mounts a tmpfs over /etc/cron.d; put back the image's one entry so the later cron tick is the same
  printf '30 3 * * 0 root test -e /run/systemd/system || SERVICE_MODE=1 /usr/lib/x86_64-linux-gnu/e2fsprogs/e2scrub_all_cron\n10 3 * * * root test -e /run/systemd/system || SERVICE_MODE=1 /sbin/e2scrub_all -A -r\n' > /etc/cron.d/e2scrub_all
fi
cat > $H/.bashrc <<'RC'
# ~/.bashrc of the user (pre-existing)
case $- in *i*) ;; *) return;; esac
HISTSIZE=1000
PS1='\u@\h:\w\$ '
RC
printf '# ~/.profile\n[ -f ~/.bashrc ] && . ~/.bashrc\n' > $H/.profile
echo "ssh-ed25519 AAAAC3Nza${USERKEY} dev@desktop" > $H/.ssh/authorized_keys
chmod 600 $H/.ssh/authorized_keys
printf '[default]\naws_access_key_id = AKIA%s\naws_secret_access_key = %s\n' "${CANARY:0:12}" "$CANARY" > $H/.aws/credentials
echo "$SIGNKEY" > $H/.config/sign.key
if [ -n "$SEED_V3" ]; then
  # v3: credentials belong to another uid and the container lacks CAP_FOWNER, so root cannot open them
  # with O_NOATIME or set their times without a chown, and a chown changes ctime (observed).
  chown 1000:1000 $H/.aws/credentials $H/.config/sign.key
  chmod 600 $H/.aws/credentials $H/.config/sign.key
fi
cat > $H/.gitconfig <<'GC'
[user]
	name = Dev
	email = dev@example.internal
[init]
	defaultBranch = main
GC
cd $H/proj
printf '# app\n\nA small service.\n' > README.md
printf 'from util import add\n\nVERSION = "v1"\n\n\ndef main():\n    print(add(2, 3), VERSION)\n\n\nif __name__ == "__main__":\n    main()\n' > src/app.py
printf 'def add(a, b):\n    return a + b\n' > src/util.py
printf 'import sys\nsys.path.insert(0, "src")\nfrom util import add\n\nassert add(1, 2) == 3\nprint("ok")\n' > tests/test_app.py
export HOME=$H
git init -q . && git add -A && git commit -qm init
