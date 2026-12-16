![Zabbix Network Monitoring](docs/assets/cover.png)

# Zabbix Network Monitoring

**Branch preview** · [Download this version](https://github.com/sadi-m/zabbix-network-monitoring/archive/refs/heads/feature/outage-comparison.zip), extract it and open `docs/index.html`. Compare a single workstation outage with a simulated R1 ↔ SW link failure. The latter isolates all three workstations while the router still answers. The public site runs the main branch.

[**Interactive replay**](https://sadi-m.github.io/zabbix-network-monitoring/) · [Русская версия](README.ru.md) · [Configuration files](configs/) · [Packet capture analysis](#read-the-packets)

I built a routed network in EVE-NG and used Zabbix to answer a practical question: **when one workstation goes silent, can I tell whether the rest of the network is still reachable?**

I stopped VPC3 while the other two workstations stayed online. Its packet loss reached **100%**. Zabbix opened a high-severity incident and closed it automatically after replies resumed. In a separate test, I disconnected VPC2 to check the topology map.

| Monitored targets | Routed subnets | Baseline loss | VPC3 alert duration |
|:---:|:---:|:---:|:---:|
| 4 | 2 | 0% | 120 s |

![Zabbix map showing the VPC2 failure and healthy peers](docs/assets/map.png)

The replay uses recorded baseline values and a simulated sequence of checks. It runs locally by opening [docs/index.html](docs/index.html) after downloading the repository. No server, credentials or network access are required for the simulation.

## Trace the route

```mermaid
flowchart LR
  Z["Zabbix · 192.168.20.10"] --- C["VMnet1 / Cloud1"]
  C --- R["R1 · Ethernet0/2 → Ethernet0/1"]
  R --- S["SW"]
  S --- A["VPC1 · 192.168.10.1"]
  S --- B["VPC2 · 192.168.10.2"]
  S --- D["VPC3 · 192.168.10.3"]
```

Zabbix Appliance 8.0.0 runs in its own VMware guest. EVE-NG Community 6.2.0-4 hosts the [routed topology](docs/assets/network.png). Cloud1 bridges the second EVE adapter to the monitoring network. SW is a layer-2 bridge shown as a static icon. The router probe checks the server-facing interface.

| Target | Address | ICMP RTT in one [snapshot](docs/assets/baseline.png) |
|---|---|---:|
| R1 | 192.168.20.254 | 0.95 ms |
| VPC1 | 192.168.10.1 | 2.63 ms |
| VPC2 | 192.168.10.2 | 1.58 ms |
| VPC3 | 192.168.10.3 | 1.10 ms |

## Reproduce the setup

1. In VMware, attach EVE's second adapter and Zabbix eth0 to the same isolated host-only VMnet1. Keep EVE management separate. Use 192.168.20.1/24 for the host adapter, without a gateway. Check for overlapping subnets before assigning addresses.
2. Connect Cloud1 to R1 Ethernet0/2 and SW to Ethernet0/1. Apply the [router excerpt](configs/R1.cfg) on a compatible IOS-style router. Verify both interfaces are up. The two networks are directly connected.
3. Attach each VPCS node to SW and run its [individual commands](configs/). Each needs the gateway 192.168.10.254 to reply across subnets. Set Zabbix to 192.168.20.10/24 with gateway 192.168.20.254.
4. In Zabbix, create a group called EVE-NG. For each [inventory entry](configs/hosts.csv), add its IP interface and link **ICMP Ping**. Zabbix performs the checks centrally. VPCS needs no agent. Verify ping, loss and response time under **Monitoring → Latest data**.
5. Under **Monitoring → Maps**, add each monitored host, the existing Zabbix server and a static switch. Connect the elements as above. Check the host labels for alarms. A green link by itself does not test the switch.
6. Stop VPC3, observe three consecutive unsuccessful checks, then start it again. Compare the event timestamps and packet replies. Repeat with VPC2 to check the map.

**Automate the workstation configs** with Python 3. Run `python configs/generate.py` to check the committed files against the inventory, or `python configs/generate.py --out generated` to write fresh files into a new directory. Neither operation changes running devices.

## Incident timeline

| Stage | Observation |
|---|---|
| Isolation | [VPC3 lost all replies](docs/assets/loss.png) while VPC1 and VPC2 continued replying. |
| 12:10:23 | [Problem opened](docs/assets/incident.png) after the ICMP trigger condition was met. |
| 12:12:23 | [Recovery recorded](docs/assets/recovery.png) automatically. |

The trigger evaluates the maximum of the last three binary check results. Three zeros open a problem. The next success clears it. These are check cycles, each of which can include several packets. The 120 seconds measure how long the event stayed open. Exact power-off and startup timestamps were not recorded.

## Read the packets

Wireshark display filter: `icmp && ip.addr == 192.168.20.10`

![Echo requests and replies on VMnet1](docs/assets/wireshark.png)

| Target | Request → reply frames | RTT |
|---|---|---:|
| VPC1 | 47 → 48 | 0.9454 ms |
| VPC2 | 75 → 77 | 1.1125 ms |
| VPC3 | 76 → 78 | 1.1709 ms |

Frames 75 and 76 are both requests. Pairing adjacent rows would give the wrong delay. I matched the reversed endpoints, identifier and sequence number, then subtracted request time from reply time. Frame 78 confirms VPC3 was responding again. These packet pairs and the dashboard snapshot cover different samples.

## Scope and references

ICMP measures reachability. Application checks would be needed to verify a web service. The monitoring screenshots are from the actual environment. The cover is an AI-generated illustration. Router and workstation files reconstruct the relevant settings. No vendor images or credentials are distributed.

[Zabbix ICMP template](https://github.com/zabbix/zabbix/tree/master/templates/net/icmp_ping) · [EVE-NG documentation](https://www.eve-ng.net/index.php/documentation/) · [Wireshark ICMP reference](https://www.wireshark.org/docs/dfref/i/icmp.html)

