# 2026-12-16 16:02:27 by RouterOS 7.25.3
# system id = 6W6SohpJsNA
#
/interface bridge
add name=loopback1 protocol-mode=none
/interface ethernet
set [ find default-name=ether1 ] disable-running-check=no name=ether2
/interface vlan
add comment=FACULTY interface=ether2 name=vlan20 vlan-id=20
/ip address
add address=192.168.56.3/24 interface=ether2 network=192.168.56.0
add address=10.20.20.1 interface=loopback1 network=10.20.20.1
/system identity
set name=R2
/ip dhcp-client
# Interface not active
add interface=*2 name=client1