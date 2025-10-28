from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import OVSController
from mininet.cli import CLI
from mininet.log import setLogLevel
from mininet.link import TCLink

class CustomTopo(Topo):
    def build(self):
        # Create switches
        s1 = self.addSwitch('s1')
        s2 = self.addSwitch('s2')
        s3 = self.addSwitch('s3')
        s4 = self.addSwitch('s4')

        # Create hosts
        h1 = self.addHost('h1', ip='10.0.0.1/24')
        h2 = self.addHost('h2', ip='10.0.0.2/24')
        h3 = self.addHost('h3', ip='10.0.0.3/24')
        h4 = self.addHost('h4', ip='10.0.0.4/24')
        dns = self.addHost('dns', ip='10.0.0.5/24')

        # Host-to-switch links (100 Mbps, 2 ms)
        self.addLink(h1, s1, cls=TCLink, bw=100, delay='2ms')
        self.addLink(h2, s2, cls=TCLink, bw=100, delay='2ms')
        self.addLink(h3, s3, cls=TCLink, bw=100, delay='2ms')
        self.addLink(h4, s4, cls=TCLink, bw=100, delay='2ms')

        # DNS resolver connected to s2 (100 Mbps, 1 ms)
        self.addLink(dns, s2, cls=TCLink, bw=100, delay='1ms')

        # Inter-switch links (match assignment diagram)
        self.addLink(s1, s2, cls=TCLink, bw=100, delay='5ms')
        self.addLink(s2, s3, cls=TCLink, bw=100, delay='8ms')
        self.addLink(s3, s4, cls=TCLink, bw=100, delay='10ms')

if __name__ == '__main__':
    setLogLevel('info')

    # Create network using our custom topology
    topo = CustomTopo()
    net = Mininet(
        topo=topo,
        link=TCLink,
        controller=lambda name: OVSController(name, ip='127.0.0.1', port=6653)
    )

    print("\n Starting network")
    net.start()

    print("\n Testing connectivity between all hosts:")
    net.pingAll()

    print("\n Now entering CLI for manual testing (ping tests, etc.)")
    CLI(net)

    print("\n Stopping network")
    net.stop()
    print("\n Network stopped successfully.")
