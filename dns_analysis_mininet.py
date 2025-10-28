import os
import time
import socket
from statistics import mean
from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import OVSController
from mininet.link import TCLink
from mininet.log import setLogLevel

# Configuration 
BASE_DIR = "/home/thipp/CN_Assignment_2"   #
TEXT_DIR = os.path.join(BASE_DIR, "dns_texts")
SUMMARY_FILE = os.path.join(TEXT_DIR, "dns_summary_mininet.txt")
os.makedirs(TEXT_DIR, exist_ok=True)



# Mininet Topology
class CustomTopo(Topo):
    def build(self):
        # Switches
        s1 = self.addSwitch('s1')
        s2 = self.addSwitch('s2')
        s3 = self.addSwitch('s3')
        s4 = self.addSwitch('s4')

        # Hosts
        h1 = self.addHost('h1', ip='10.0.0.1/24')
        h2 = self.addHost('h2', ip='10.0.0.2/24')
        h3 = self.addHost('h3', ip='10.0.0.3/24')
        h4 = self.addHost('h4', ip='10.0.0.4/24')
        dns = self.addHost('dns', ip='10.0.0.5/24')

        # Links (same as your topology)
        self.addLink(h1, s1, cls=TCLink, bw=100, delay='2ms')
        self.addLink(h2, s2, cls=TCLink, bw=100, delay='2ms')
        self.addLink(h3, s3, cls=TCLink, bw=100, delay='2ms')
        self.addLink(h4, s4, cls=TCLink, bw=100, delay='2ms')
        self.addLink(dns, s2, cls=TCLink, bw=100, delay='1ms')
        self.addLink(s1, s2, cls=TCLink, bw=100, delay='5ms')
        self.addLink(s2, s3, cls=TCLink, bw=100, delay='8ms')
        self.addLink(s3, s4, cls=TCLink, bw=100, delay='10ms')



# DNS Resolution Helper 
def resolve_domain(domain):
    """Resolve one domain and return latency (ms)"""
    try:
        start = time.time()
        socket.gethostbyname(domain)
        latency = (time.time() - start) * 1000
        return latency, True
    except Exception:
        return None, False


def analyze_host(host_name, pcap_num):
    """Perform DNS resolution for a single host."""
    input_file = os.path.join(TEXT_DIR, f"PCAP_{pcap_num}_{host_name.upper()}_dns.txt")
    if not os.path.exists(input_file):
        print(f"[{host_name}] Input file not found: {input_file}")
        return None

    output_file = os.path.join(TEXT_DIR, f"PCAP_{pcap_num}_{host_name.upper()}_dns_mininet.txt")

    with open(input_file, "r") as f:
        domains = [line.strip() for line in f if line.strip()]

    total = len(domains)
    if total == 0:
        print(f"[{host_name}] No domains to resolve.")
        return None

    print(f"[{host_name}] Starting DNS analysis for {total} domains...")
    success_latencies, failed, results = [], 0, []
    start_time = time.time()

    for i, domain in enumerate(domains, 1):
        latency, success = resolve_domain(domain)
        if success:
            success_latencies.append(latency)
            results.append((domain, "SUCCESS", f"{latency:.2f}"))
        else:
            failed += 1
            results.append((domain, "FAIL", "-"))

        if i % 10 == 0 or i == total:
            percent = (i / total) * 100
            print(f"[{host_name}] Progress: {percent:.1f}% ({i}/{total})")

    duration = time.time() - start_time
    throughput = total / duration if duration > 0 else 0
    avg_latency = mean(success_latencies) if success_latencies else 0
    success = total - failed

    # Save results
    with open(output_file, "w") as out:
        header = f"{'Domain':50s} | {'Status':10s} | {'Latency (ms)':>12s}\n"
        out.write("-" * len(header) + "\n")
        out.write(header)
        out.write("-" * len(header) + "\n")
        for domain, status, latency in results:
            out.write(f"{domain:50s} | {status:10s} | {latency:>12s}\n")
        out.write("-" * len(header) + "\n")
        out.write(f"Total: {total:4d} | Success: {success:4d} | Failed: {failed:4d}\n")
        out.write(f"Average Latency: {avg_latency:.2f} ms | Throughput: {throughput:.2f} qps\n")
        out.write("-" * len(header) + "\n")

    print(f"[{host_name}] Done. Results saved → {output_file}")
    return (host_name, total, success, failed, avg_latency, throughput)



# Main Workflow 
def run_inside_mininet():
    """Start topology, run DNS tests, and summarize."""
    setLogLevel('info')
    topo = CustomTopo()
    net = Mininet(topo=topo, link=TCLink,
                  controller=lambda name: OVSController(name, ip='127.0.0.1', port=6653))
    print("\n Starting Mininet simulation...")
    net.start()
    net.pingAll()

    # Each host will execute its own analysis in the same environment
    mapping = {"h1": 1, "h2": 2, "h3": 3, "h4": 4}
    summary = []

    for hname, pnum in mapping.items():
        print(f"\n--- Running DNS analysis for {hname.upper()} ---")
        result = analyze_host(hname, pnum)
        if result:
            summary.append(result)

    # Stop network
    print("\n Stopping network...")
    net.stop()

    # Write summary file
    with open(SUMMARY_FILE, "w") as sf:
        sf.write("-" * 90 + "\n")
        sf.write("DNS Resolution Summary (Inside Mininet)\n")
        sf.write("-" * 90 + "\n")
        sf.write(f"{'Host':6s} | {'Total':>6s} | {'Success':>7s} | {'Fail':>5s} | {'Avg Latency (ms)':>17s} | {'Throughput (qps)':>18s}\n")
        sf.write("-" * 90 + "\n")
        for host, total, success, failed, avg_latency, throughput in summary:
            sf.write(f"{host:6s} | {total:6d} | {success:7d} | {failed:5d} | {avg_latency:17.2f} | {throughput:18.2f}\n")
        sf.write("-" * 90 + "\n")

    print(f"\n Summary written to {SUMMARY_FILE}")
# ------------------------------------

if __name__ == "__main__":
    run_inside_mininet()
