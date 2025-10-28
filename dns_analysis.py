import os
import time
import socket
from statistics import mean

def resolve_domain(domain):
    """Resolve one domain using system DNS and measure lookup latency (ms)."""
    try:
        start = time.time()
        socket.gethostbyname(domain)
        latency = (time.time() - start) * 1000
        return latency, True
    except Exception:
        return None, False

def analyze_dns_from_txt(input_dir="dns_texts"):
    """Analyze DNS resolutions for all .txt files and save results in same folder neatly."""
    if not os.path.exists(input_dir):
        print(f" Input directory '{input_dir}' not found.")
        return

    txt_files = [
        f for f in os.listdir(input_dir)
        if f.endswith(".txt") and not f.endswith("_results.txt") and f != "dns_summary.txt"
    ]
    if not txt_files:
        print(f" No valid domain files found in '{input_dir}'")
        return

    print("-" * 70)
    print("DNS Resolution Analysis (Default System Resolver)")
    print("-" * 70)

    summary = []

    for txt_file in sorted(txt_files):
        file_path = os.path.join(input_dir, txt_file)
        output_file = os.path.join(input_dir, txt_file.replace(".txt", "_results.txt"))

        print(f"\nProcessing: {txt_file}")

        with open(file_path, "r") as f:
            domains = [line.strip() for line in f if line.strip()]

        total = len(domains)
        success_latencies = []
        failed = 0
        results = []

        start_time = time.time()

        for i, domain in enumerate(domains, 1):
            latency, success = resolve_domain(domain)
            if success:
                success_latencies.append(latency)
                results.append((domain, "SUCCESS", f"{latency:.2f}"))
            else:
                failed += 1
                results.append((domain, "FAIL", "-"))

            # Progress
            percent = (i / total) * 100
            print(f"\r    [{percent:6.2f}%] {i}/{total} domains", end="")

        print()  # newline after progress

        duration = time.time() - start_time
        throughput = total / duration if duration > 0 else 0
        avg_latency = mean(success_latencies) if success_latencies else 0
        success = total - failed

        # Save neatly formatted table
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

        summary.append((txt_file, total, success, failed, avg_latency, throughput))

    # Write summary table (also neatly formatted)
    summary_file = os.path.join(input_dir, "dns_summary.txt")
    with open(summary_file, "w") as sf:
        sf.write("-" * 90 + "\n")
        sf.write("DNS Resolution Summary\n")
        sf.write("-" * 90 + "\n")
        sf.write(f"{'File':30s} | {'Total':>6s} | {'Success':>7s} | {'Fail':>5s} | {'Avg Latency (ms)':>17s} | {'Throughput (qps)':>18s}\n")
        sf.write("-" * 90 + "\n")
        for name, total, success, failed, avg_latency, throughput in summary:
            sf.write(f"{name:30s} | {total:6d} | {success:7d} | {failed:5d} | {avg_latency:17.2f} | {throughput:18.2f}\n")
        sf.write("-" * 90 + "\n")

    print(f"\n Results saved inside '{input_dir}/' (including dns_summary.txt)")

if __name__ == "__main__":
    analyze_dns_from_txt()
