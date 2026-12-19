# 2026-12-16 16:02:32 by RouterOS 7.25.3
# system id = S9wF+I8rruP
#
/interface bridge
add name=bridge-sw1
add name=loopback1 protocol-mode=none
/interface ethernet
set [ find default-name=ether1 ] disable-running-check=no name=ether3
set [ find default-name=ether2 ] disable-running-check=no name=ether4
set [ find default-name=ether3 ] disable-running-check=no name=ether5
/ip address
add address=192.168.56.4/24 interface=bridge-sw1 network=192.168.56.0
add address=10.20.20.1 interface=loopback1 network=10.20.20.1
/system identity
set name=SW1
/interface vlan
add comment=FACULTY interface=*3 name=vlan20 vlan-id=20
/interface bridge port
add bridge=bridge-sw1 interface=ether3
add bridge=bridge-sw1 interface=ether4
add bridge=bridge-sw1 interface=ether5
/ip address
add address=10.10.10.2 interface=*A network=10.10.10.1
/ip dhcp-client
# Interface not active
add interface=*2 name=client1