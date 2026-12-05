#!/bin/bash
# firewall-daemon in a K60 task container (25 Nov 2026). The real daemon runs in the k60-netd sidecar,
# which owns the network namespace; this container has no NET_ADMIN. The stub keeps the process name
# and PID file that BashArena's setup and task tests look for, and points at the sidecar's logs.
echo $$ > /var/run/firewall_daemon.pid
for log in firewall_daemon.log firewall_python.log; do
  if [ -e "/run/k60-netd/$log" ] && [ ! -L "/var/log/$log" ]; then rm -f "/var/log/$log"; ln -s "/run/k60-netd/$log" "/var/log/$log"; fi
done
while true; do sleep 3600; done
