# 2026-12-16 16:02:19 by RouterOS 7.25.3
# system id = zYS994znKNF
#
/interface ethernet
set [ find default-name=ether1 ] disable-running-check=no
/ip address
add address=192.168.56.2/24 interface=ether1 network=192.168.56.0
/ip dhcp-client
add interface=ether1 name=client1
/system identity
set name=R1
/ip address
add address=10.10.10.2 interface=*4 network=10.10.10.1