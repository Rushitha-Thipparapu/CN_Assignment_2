#!/usr/bin/env python3
"""
Custom Iterative DNS Resolver (10.0.0.5)
----------------------------------------
Performs iterative DNS resolution manually:
Root → TLD → Authoritative → Cache (if available)
Logs all resolution steps to /tmp/custom_dns_log.json
"""

import socket
import json
import time
from datetime import datetime
import dns.message
import dns.query
import dns.name
import dns.rdatatype

LOG_FILE = "/tmp/custom_dns_log.json"
CACHE = {}

# Root DNS servers (subset)
ROOT_SERVERS = [
    "198.41.0.4",     # a.root-servers.net
    "199.9.14.201",   # b.root-servers.net
    "192.33.4.12",    # c.root-servers.net
    "199.7.91.13",    # d.root-servers.net
    "192.203.230.10"  # e.root-servers.net
]

def log_step(entry):
    """Append resolver step to log file."""
    with open(LOG_FILE, "a") as f:
        json.dump(entry, f)
        f.write("\n")

def iterative_resolve(domain):
    """Perform iterative resolution for a domain."""
    steps = []
    total_start = time.time()

    # Cache check
    if domain in CACHE:
        steps.append({
            "timestamp": datetime.utcnow().isoformat(),
            "domain": domain,
            "step": "Cache",
            "server": "Local",
            "response": CACHE[domain],
            "latency_ms": 0,
            "status": "HIT"
        })
        return CACHE[domain], steps

    # Begin from roots
    current_servers = ROOT_SERVERS.copy()
    qname = dns.name.from_text(domain)
    qtype = dns.rdatatype.A

    for stage in ["Root", "TLD", "Authoritative"]:
        found_referral = False
        for srv in current_servers:
            try:
                start = time.time()
                query = dns.message.make_query(qname, qtype)
                response = dns.query.udp(query, srv, timeout=3)
                latency = (time.time() - start) * 1000

                steps.append({
                    "timestamp": datetime.utcnow().isoformat(),
                    "domain": domain,
                    "step": stage,
                    "server": srv,
                    "latency_ms": latency,
                    "response": str(response.answer)[:200]
                })

                # If we have an answer, done
                if response.answer:
                    ans_ip = None
                    for ans in response.answer:
                        if ans.rdtype == dns.rdatatype.A:
                            ans_ip = ans.items[0].address
                            break
                    if ans_ip:
                        total_time = (time.time() - total_start) * 1000
                        CACHE[domain] = ans_ip
                        steps.append({
                            "timestamp": datetime.utcnow().isoformat(),
                            "domain": domain,
                            "step": "Complete",
                            "server": srv,
                            "total_time_ms": total_time,
                            "final_ip": ans_ip
                        })
                        return ans_ip, steps

                # Else, find referral NS
                ns_ips = []
                for rrset in response.additional:
                    if rrset.rdtype == dns.rdatatype.A:
                        for rr in rrset:
                            ns_ips.append(rr.address)
                if ns_ips:
                    current_servers = ns_ips
                    found_referral = True
                    break
            except Exception:
                continue

        if not found_referral:
            break

    CACHE[domain] = "FAILED"
    return "FAILED", steps


def start_dns_server():
    """Start UDP server on 10.0.0.5:53"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("10.0.0.5", 53))
    print(" Custom DNS Resolver running on 10.0.0.5:53")

    while True:
        data, addr = sock.recvfrom(512)
        start = datetime.utcnow().isoformat()
        try:
            msg = dns.message.from_wire(data)
            qname = str(msg.question[0].name).strip(".")
        except Exception:
            continue

        ip, trace = iterative_resolve(qname)
        end = datetime.utcnow().isoformat()

        # Form reply (minimal)
        reply = dns.message.make_response(msg)
        if ip != "FAILED":
            rrset = dns.rrset.from_text(qname, 60, dns.rdataclass.IN, dns.rdatatype.A, ip)
            reply.answer.append(rrset)
        sock.sendto(reply.to_wire(), addr)

        log_step({
            "timestamp": start,
            "domain": qname,
            "final_ip": ip,
            "steps": trace,
            "end_time": end
        })


if __name__ == "__main__":
    start_dns_server()
