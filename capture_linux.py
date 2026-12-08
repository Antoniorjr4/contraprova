"""Collect real loopback observations and independently read them via sysfs."""
import argparse
import json
from pathlib import Path
import socket
import time


def counters():
    base=Path("/sys/class/net/lo/statistics")
    return [int((base/k).read_text()) for k in ("rx_bytes","rx_packets")]


def observe():
    for _ in range(40):
        before=counters()
        text=Path("/proc/net/dev").read_text()
        row=next(line for line in text.splitlines() if line.lstrip().startswith("lo:"))
        proc=list(map(int,row.split(":")[1].split()[:2]))
        after=counters()
        if before==proc==after: return proc,after
        time.sleep(.01)
    raise RuntimeError("loopback em uso contínuo; não foi possível obter uma leitura estável")


def capture():
    proc,sysfs=observe()
    rows=[proc]; witness=[sysfs]
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as rx, socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sender:
        rx.bind(("127.0.0.1",0)); rx.settimeout(1)
        for size in (37,83,149,233,61,103):
            sender.sendto(b"x"*size,rx.getsockname())
            rx.recvfrom(2048)
            proc,sysfs=observe(); rows.append(proc); witness.append(sysfs)
    # Preserve deltas on long-lived machines whose absolute totals exceed the DSL range.
    samples=[[v-base for v,base in zip(row,rows[0])] for row in rows]
    result={"manuals":["Linux loopback A is the running total of received octets. B counts packets. Extract received bytes per interval from A. The counter restarts from zero on reset. One tick is one byte.",
                       "RX bytes is the cumulative first receive field from proc net dev. Lane A increments once per received byte. Return successive increases, counting from zero after reset."],
            "allow_wrap":False,"samples":samples,"anchors":{str(i):witness[i][0]-witness[i-1][0] for i in (1,3,6)}}
    return result,{"proc_net_dev":rows,"sysfs":witness,"truth":[b[0]-a[0] for a,b in zip(witness,witness[1:])]}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    args=parser.parse_args(); args.directory.mkdir(parents=True,exist_ok=False)
    item,source=capture()
    for name,data in (("input",item),("source",source)):
        (args.directory/(name+".json")).write_text(json.dumps(data,indent=2)+"\n")
