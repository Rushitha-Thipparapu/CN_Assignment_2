#!/usr/bin/env python3
"""
Question 4 – Custom DNS Resolver Evaluation
-------------------------------------------
Uses your custom iterative resolver running inside dns host (10.0.0.5)
to resolve domains extracted from PCAP files.
"""

import os
import time
import json
from datetime import datetime
from statistics import mean
from scapy.all import PcapReader, DNS, DNSQR
from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import OVSController
from mininet.link import TCLink
from mininet.log import setLogLevel


class DNSTopo(Topo):
    def build(self):
        s1, s2 = self.addSwitch("s1"), self.addSwitch("s2")
        dns = self.addHost("dns", ip="10.0.0.5/24")
        h1 = self.addHost("h1", ip="10.0.0.1/24")
        h2 = self.addHost("h2", ip="10.0.0.2/24")
        h3 = self.addHost("h3", ip="10.0.0.3/24")
        h4 = self.addHost("h4", ip="10.0.0.4/24")

        self.addLink(dns, s1, cls=TCLink, bw=100, delay="2ms")
        for h in [h1, h2, h3, h4]:
            self.addLink(h, s2, cls=TCLink, bw=100, delay="2ms")
        self.addLink(s1, s2, cls=TCLink, bw=100, delay="5ms")


def extract_domains(pcap_file, limit=100):
    domains = set()
    with PcapReader(pcap_file) as pcap:
        for pkt in pcap:
            if pkt.haslayer(DNS) and pkt[DNS].qr == 0:
                name = pkt[DNSQR].qname.decode().strip(".")
                if "." in name:
                    domains.add(name.lower())
                    if len(domains) >= limit:
                        break
    return sorted(domains)


def run_dns_tests(host, domains):
    results, success_latencies = [], []
    for i, domain in enumerate(domains, 1):
        start_ts = datetime.utcnow().isoformat()
        out = host.cmd(f"dig +stats +time=5 +tries=1 {domain} @10.0.0.5")
        end_ts = datetime.utcnow().isoformat()

        latency, ip = 0, "FAILED"
        for line in out.splitlines():
            if "Query time:" in line:
                latency = float(line.split(":")[1].split()[0])
            elif line.strip() and not line.startswith(";") and "\tIN\tA\t" in line:
                ip = line.split()[-1]

        if ip != "FAILED":
            success_latencies.append(latency)

        results.append({
            "timestamp": start_ts,
            "domain": domain,
            "ip": ip,
            "latency_ms": latency,
            "dns_server": "10.0.0.5",
            "end_time": end_ts
        })

        if i % 10 == 0 or i == len(domains):
            print(f"[{i}/{len(domains)}] {domain} -> {ip} ({latency:.2f} ms)")

    avg_latency = mean(success_latencies) if success_latencies else 0
    return results, avg_latency


def save_logs(host_name, results, avg_latency):
    os.makedirs("dns_logs_custom", exist_ok=True)
    txt_path = f"dns_logs_custom/PCAP_{host_name.upper()}_dns_custom.txt"
    json_path = f"dns_logs_custom/PCAP_{host_name.upper()}_dns_detailed.json"

    with open(txt_path, "w") as f:
        f.write(f"{'Domain':50} | {'IP':20} | {'Latency(ms)':>12}\n")
        f.write("-" * 85 + "\n")
        for r in results:
            f.write(f"{r['domain']:<50} | {r['ip']:<20} | {r['latency_ms']:>12.2f}\n")
        f.write(f"\nAverage latency: {avg_latency:.2f} ms\n")

    with open(json_path, "w") as jf:
        json.dump(results, jf, indent=2)

    print(f"[{host_name}] Saved → {txt_path}, {json_path}")


def main():
    setLogLevel("info")
    topo = DNSTopo()
    net = Mininet(topo=topo, controller=lambda n: OVSController(n), link=TCLink)
    net.start()
    net.pingAll()

    dns = net.get("dns")
    dns.cmd("pkill -f custom_dns_server.py 2>/dev/null")
    print("[+] Starting custom_dns_server.py inside dns host (background)...")
    dns.cmd("python3 /home/thipp/CN_Assignment_2/custom_dns_server.py > /tmp/custom_dns_server.out 2>&1 &")
    time.sleep(6)

    if "running" in dns.cmd("netstat -tuln | grep :53"):
        print(" DNS server appears to be listening inside dns host.")
    else:
        print("  DNS server not confirmed as listening; check /tmp/custom_dns_server.out inside dns host.")

    mapping = {
        "h1": "PCAP_1_H1.pcap",
        "h2": "PCAP_2_H2.pcap",
        "h3": "PCAP_3_H3.pcap",
        "h4": "PCAP_4_H4.pcap"
    }

    pcap_dir = "/home/thipp/CN_Assignment_2/pcap_files"
    for host_name, file_name in mapping.items():
        pcap_path = os.path.join(pcap_dir, file_name)
        print(f"\n[{host_name.upper()}] Reading PCAP: {pcap_path}")
        domains = extract_domains(pcap_path)
        host = net.get(host_name)
        print(f"[{host_name}] {len(domains)} domains extracted. Running lookups via 10.0.0.5...")
        results, avg_latency = run_dns_tests(host, domains)
        save_logs(host_name, results, avg_latency)

    print("\n All done. Logs saved in dns_logs_custom/")
    net.stop()


if __name__ == "__main__":
    main()
