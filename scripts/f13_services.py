"""Fixed lifecycle commands for the existing local services, never job dispatch.

Start defaults to observation. No shell, arbitrary command, provider call or
automatic queue recovery is part of activation. Normal legacy startup is unchanged.
"""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
STATE=ROOT/'work/f13_service_activation.json'
LOGS=ROOT/'work/f13_service_logs'
ENDPOINTS={'flow':(5050,'/v1/automaton/status')}


def read(path):
    try:return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    except (OSError,ValueError):return {}


def status(name):
    port,endpoint=ENDPOINTS[name]
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}{endpoint}',timeout=2) as response:
            data=json.load(response)
        out={'reachable':True,'port':port,'http_status':200}
        for key in ('ok','version','ui_mode','f13_free_only','f13_internal_retry_guard','host_mtime',
                    'f13_available_models','f13_free_ready','bridge_connected','queued'):
            if type(data.get(key)) in (str,int,bool):out[key]=data[key]
        return out
    except Exception as exc:return {'reachable':False,'port':port,'error_type':type(exc).__name__}


def commands():
    import flow_integration
    extension,_=flow_integration.extension_paths()
    return {'flow':[sys.executable,'-B','-u',str(Path(extension)/'servidor_ia_flow.py')]}


def _listening(port):
    try:
        with socket.create_connection(('127.0.0.1',port),timeout=.3):return True
    except OSError:return False


def start(selected=None):
    env=os.environ.copy()
    token_path=ROOT/'work/.studio_local_token'
    token=token_path.read_text(encoding='utf-8').strip()
    if len(token)<32:raise RuntimeError('Existing shared token invalid; refusing to replace authentication')
    env.update(F13_OBSERVE_ONLY='1',REINICIA_STUDIO_TOKEN=token,REINICIA_NO_BROWSER='1',
               HYPERFRAMES_TELEMETRY_DISABLED='1',PYTHONDONTWRITEBYTECODE='1',F13_NO_AUTO_LAUNCH_CHROME='1')
    registry=read(STATE);records=registry.setdefault('services',{});LOGS.mkdir(parents=True,exist_ok=True)
    fixed=commands()
    for name in selected or ENDPOINTS:
        current=status(name)
        if current['reachable']:
            # An existing process is observed, never adopted or killed.
            if name not in records:records[name]={'owned':False,'status':current}
            continue
        if _listening(ENDPOINTS[name][0]):raise RuntimeError('Port occupied by unverified service: '+name)
        cmd=fixed[name]
        if not Path(cmd[0]).is_file() or not Path(cmd[3]).is_file():
            raise RuntimeError('Existing service executable/source missing: '+name)
        cwd=Path(cmd[3]).parent
        log=LOGS/(name+'-'+str(time.time_ns())+'.log')
        with log.open('w',encoding='utf-8') as stream:
            proc=subprocess.Popen(cmd,cwd=cwd,env=env,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),close_fds=True)
        records[name]={'owned':True,'pid':proc.pid,'command':cmd,'started_ns':time.time_ns(),
                       'mode':'observe_only','log':str(log),'source_sha256':hashlib.sha256(Path(cmd[3]).read_bytes()).hexdigest()}
        registry['observation_only']=True
        from media_tools import atomic_write_json
        atomic_write_json(str(STATE),registry,indent=2)
        deadline=time.monotonic()+20
        while time.monotonic()<deadline and proc.poll() is None:
            if status(name)['reachable']:break
            time.sleep(.4)
        records[name]['status']=status(name)
        atomic_write_json(str(STATE),registry,indent=2)
    return {'mode':'observe_only','services':{name:status(name) for name in ENDPOINTS},'registry':str(STATE)}


def stop(selected=None):
    """Validate PID identity against Windows process command before termination."""
    import ctypes
    from ctypes import wintypes
    records=read(STATE).get('services',{});result={}
    for name in selected or reversed(tuple(ENDPOINTS)):
        row=records.get(name,{})
        if not row.get('owned'):
            result[name]='not owned; untouched';continue
        # Native Windows read-only command-line query, no string-built shell.
        query=subprocess.run(['powershell','-NoProfile','-Command',
            'Get-CimInstance Win32_Process -Filter "ProcessId = '+str(int(row['pid']))+'" | Select-Object ProcessId,CommandLine,CreationDate | ConvertTo-Json -Compress'],
            capture_output=True,text=True,timeout=10,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:actual=json.loads(query.stdout)
        except ValueError:result[name]='not running or identity unavailable; untouched';continue
        expected=row['command'][3]
        if not actual or expected.lower() not in str(actual.get('CommandLine','')).lower():
            result[name]='PID identity mismatch; untouched';continue
        created=re.search(r'Date\((\d+)',str(actual.get('CreationDate','')))
        if not created or abs(int(created[1])*1_000_000-row['started_ns'])>30_000_000_000:
            result[name]='Process creation time mismatch/unavailable; untouched';continue
        subprocess.run(['taskkill','/PID',str(row['pid']),'/T','/F'],capture_output=True,timeout=15,
                       creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        result[name]='owned process stopped'
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('start','status','stop'));p.add_argument('--service',choices=tuple(ENDPOINTS))
    args=p.parse_args();selected=[args.service] if args.service else None
    if args.action=='start':result=start(selected)
    elif args.action=='stop':result=stop(selected)
    else:result={name:status(name) for name in selected or ENDPOINTS}
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
