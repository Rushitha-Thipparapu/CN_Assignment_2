import os
import glob
from scapy.all import PcapReader, DNS, DNSQR

INPUT_DIR = "pcap_files"
OUTPUT_DIR = "dns_texts"
PROGRESS_STEP = 1000  # print progress every 1000 packets

def filter_domain(domain):
    """Return True if domain is public and not local."""
    if not domain or '.' not in domain:
        return False
    domain = domain.lower()
    if domain.endswith('.local') or domain.startswith('_'):
        return False
    return True

def parse_pcap_file(file_path):
    """Extract DNS query names from a single PCAP file with progress."""
    domains_set = set()
    packets_read = 0

    try:
        with PcapReader(file_path) as pcap:
            for pkt in pcap:
                packets_read += 1
                if pkt.haslayer(DNS) and pkt[DNS].qr == 0:
                    try:
                        name = pkt[DNSQR].qname.decode().rstrip('.')
                        if filter_domain(name):
                            domains_set.add(name)
                    except:
                        continue

                # Print progress every PROGRESS_STEP packets
                if packets_read % PROGRESS_STEP == 0:
                    print(f"  {packets_read} packets processed... Domains found: {len(domains_set)}")

    except Exception as e:
        print(f"Error reading {file_path}: {e}")
    
    print(f"Finished processing {packets_read} packets. Total domains: {len(domains_set)}")
    return sorted(domains_set), packets_read

def write_domains_to_file(domains, filename):
    """Write a list of domains to a TXT file."""
    with open(filename, 'w') as f:
        for d in domains:
            f.write(d + "\n")

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    pcap_files = glob.glob(os.path.join(INPUT_DIR, "*.pcap"))

    if not pcap_files:
        print("No PCAP files found in the input directory.")
        return

    summary = []

    for pcap in pcap_files:
        file_name = os.path.basename(pcap).replace('.pcap', '')
        output_file = os.path.join(OUTPUT_DIR, f"{file_name}_dns.txt")
        print(f"\nProcessing {file_name}...")
        domains, total_packets = parse_pcap_file(pcap)
        write_domains_to_file(domains, output_file)
        summary.append((file_name, len(domains), total_packets))

    print("\nExtraction Summary:")
    for fname, num_domains, total_pkts in summary:
        print(f"{fname:30s} | Domains: {num_domains:4d} | Packets: {total_pkts:6d}")
    print(f"\nProcessed {len(summary)} PCAP files successfully.")

if __name__ == "__main__":
    main()
