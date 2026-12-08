"""Warm, local resource sample on the captured Linux input (Linux procfs)."""
import argparse
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time
ROOT=Path(__file__).resolve().parents[1]


def ticks(pid):
    raw=Path(f"/proc/{pid}/stat").read_text().split(") ",1)[1].split()
    return (int(raw[11])+int(raw[12]))/os.sysconf("SC_CLK_TCK")


def children():
    use=resource.getrusage(resource.RUSAGE_CHILDREN)
    return use.ru_utime+use.ru_stime


def main():
    p=argparse.ArgumentParser();p.add_argument("--pid",type=int,required=True);p.add_argument("--port",type=int,default=18381)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args();result=[]
    with tempfile.TemporaryDirectory() as scratch:
        for i in range(5):
            for engine in (("ath","python") if i%2==0 else ("python","ath")):
                old_cpu,old_model,start=children(),ticks(a.pid),time.monotonic()
                proc=subprocess.run([sys.executable,str(ROOT/"contraprova.py"),"--state",scratch,"run",
                        str(ROOT/"evidence/linux/input.json"),"--engine",engine,"--local-port",str(a.port)],
                        capture_output=True,text=True,check=True)
                model_cpu,worker_cpu=ticks(a.pid)-old_model,children()-old_cpu
                rss=next(line for line in Path(f"/proc/{a.pid}/status").read_text().splitlines() if line.startswith("VmRSS:"))
                result.append({"round":i+1,"engine":engine,"wall_s":time.monotonic()-start,"runner_cpu_s":worker_cpu,
                               "model_cpu_s":model_cpu,"model_rss_kib":int(rss.split()[1]),"verdict":json.loads(proc.stdout)["verdict"]})
    a.out.write_text(json.dumps(result,indent=2)+"\n")
if __name__=="__main__":main()
