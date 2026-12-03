import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import re
import sqlite3
import stat
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from importlib.resources import files

LESSONS = json.loads(files('linux_academy').joinpath('lessons.json').read_text(encoding='utf-8'))
LEVELS = ['Foundation', 'Essentials', 'System Administration', 'Networking', 'Automation', 'Security', 'Infrastructure', 'Expert']
ROOT = Path(os.environ.get('LINUX_ACADEMY_HOME', str(Path.home()/'.local/share/linux-academy'))).expanduser().resolve()

class Progress:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.root/'progress.sqlite3')
        self.db.execute('''CREATE TABLE IF NOT EXISTS progress (id TEXT PRIMARY KEY, theory INTEGER DEFAULT 0, practice INTEGER DEFAULT 0, lab INTEGER DEFAULT 0, quiz INTEGER DEFAULT 0, attempts INTEGER DEFAULT 0, updated TEXT)''')
        self.db.execute('CREATE TABLE IF NOT EXISTS projects (id INTEGER PRIMARY KEY, updated TEXT)')
        self.db.commit()
    def project_done(self):
        return {row[0] for row in self.db.execute('SELECT id FROM projects')}
    def mark_project(self, project_id):
        self.db.execute('INSERT OR REPLACE INTO projects(id,updated) VALUES (?,?)',(project_id,datetime.now(timezone.utc).isoformat()))
        self.db.commit()
    def get(self, lesson_id):
        row = self.db.execute('SELECT theory,practice,lab,quiz,attempts FROM progress WHERE id=?',(lesson_id,)).fetchone()
        return dict(zip(('theory','practice','lab','quiz','attempts'),row or (0,0,0,0,0)))
    def mark(self, lesson_id, field):
        if field not in ('theory','practice','lab','quiz','attempts'): raise ValueError(field)
        self.db.execute('INSERT OR IGNORE INTO progress(id) VALUES (?)',(lesson_id,))
        expr = 'attempts+1' if field == 'attempts' else '1'
        self.db.execute(f'UPDATE progress SET {field}={expr}, updated=? WHERE id=?',(datetime.now(timezone.utc).isoformat(),lesson_id))
        self.db.commit()
    def complete(self, lesson_id):
        p=self.get(lesson_id)
        return all(p[k] for k in ('theory','practice','lab','quiz'))
    def workspace(self, lesson_id):
        p=self.root/'labs'/lesson_id
        p.mkdir(parents=True,exist_ok=True)
        return p
    def close(self): self.db.close()

def inside(root, name):
    p = root/name
    if not p.resolve().is_relative_to(root.resolve()): raise ValueError('path outside workspace')
    return p

def read(p):
    if not p.is_file() or p.stat().st_size > 1024*1024: raise ValueError('ต้องมีไฟล์ขนาดไม่เกิน 1 MiB')
    return p.read_text(encoding='utf-8').strip()

def check(lesson, root, *, run_scripts=False):
    k, v = lesson['check'], lesson['expected']
    root = Path(root).resolve()
    try:
        if k == 'exact': ok=read(inside(root,'result.txt'))==v
        elif k == 'uid': ok=read(inside(root,'result.txt'))==str(os.getuid())
        elif k == 'regex': ok=bool(re.search(v,read(inside(root,'result.txt'))))
        elif k == 'dir': ok=inside(root,v).is_dir()
        elif k == 'file':
            n,val=v.split('=',1); ok=read(inside(root,n))==val
        elif k == 'regexfile':
            n,val=v.split('=',1); ok=bool(re.search(val,read(inside(root,n))))
        elif k == 'mode':
            n,val=v.split('=',1); ok=stat.S_IMODE(inside(root,n).stat().st_mode)==int(val,8)
        elif k == 'size':
            n,val=v.split('=',1); p=inside(root,n); ok=p.is_file() and p.stat().st_size==int(val)
        elif k == 'symlink':
            n,val=v.split('=',1); p=inside(root,n); ok=p.is_symlink() and os.readlink(p)==val and p.is_file()
        elif k == 'archive':
            n,member,val=v.split('=',2)
            with tarfile.open(inside(root,n),'r:*') as t:
                m=t.getmember(member)
                if not m.isfile() or m.size>1024*1024: return False,'archive member ไม่ถูกต้อง'
                with t.extractfile(m) as f: ok=f.read().decode().strip()==val
        elif k == 'checksum':
            n,target=v.split('=',1); expected=hashlib.sha256(inside(root,target).read_bytes()).hexdigest()
            ok=read(inside(root,n)) in (expected+'  '+target,expected+' *'+target)
        elif k == 'script':
            if not run_scripts: return False,'ต้องอนุญาต --run-scripts เพื่อรัน script ของคุณเองใน Lab VM'
            p=inside(root,'script.sh')
            if not p.is_file(): return False,'ไม่พบ script.sh'
            cases={'echoarg':[(('hello world',),0,'hello world'),(('a * b',),0,'a * b')], 'parity':[(('2',),0,'even'),(('7',),0,'odd'),(('0',),0,'even'),(('-3',),0,'odd')], 'filetest':[(('script.sh',),0,'ok'),(('missing-academy-file',),1,None)]}[v]
            ok=True
            for args,code,output in cases:
                r=subprocess.run(['bash',str(p),*args],cwd=root,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=5)
                ok=ok and r.returncode==code and (output is None or r.stdout.strip()==output)
        else: return False,'unknown checker'
        return ok, 'ผ่าน' if ok else 'ยังไม่ผ่าน: ตรวจชื่อไฟล์ เนื้อหา และเงื่อนไขในโจทย์อีกครั้ง'
    except (OSError, ValueError, KeyError, tarfile.TarError, subprocess.TimeoutExpired) as e:
        return False, f'ตรวจไม่ได้: {e}'

def lesson_by_id(value):
    lid=str(value).zfill(2)
    for item in LESSONS:
        if item['id']==lid: return item
    raise SystemExit('Lesson ID ต้องอยู่ระหว่าง 01–48')

def status(p):
    done=sum(p.complete(l['id']) for l in LESSONS)
    print(f'\nLinux Academy: {done}/{len(LESSONS)} บท ({done/len(LESSONS):.1%})')
    for i,level in enumerate(LEVELS,1):
        subset=[l for l in LESSONS if l['level']==i]; n=sum(p.complete(l['id']) for l in subset)
        print(f'{i}. {level:24} {"█"*n}{"░"*(len(subset)-n)} {n}/{len(subset)}')

    print(f"VM projects (self-verified): {len(p.project_done())}/8")

def show(l,p):
    print(f'\n[{l["id"]}] {l["title"]}\nTools: {l["tools"]}\n\nTHEORY\n{l["theory"]}\n\nPRACTICE (รันเองใน Bash ไม่ใช่ใน prompt ของ Academy)\n{l["practice"]}\n\nLAB\n{l["task"]}\nWorkspace: {p.workspace(l["id"])}')
    print('ประเภทการตรวจ: '+('ตรวจรูปแบบหลักฐาน/เอกสาร ไม่ยืนยันการตั้งค่าจริง' if l['check'] in ('regexfile','regex','exact') else 'ตรวจ artifact หรือทดสอบพฤติกรรมตามโจทย์'))

def prompt(msg):
    return input(msg).strip()

def learn(l,p,run_scripts):
    lid=l['id']; show(l,p)
    if not p.get(lid)['theory']:
        if prompt('\nStep 1: อ่าน Theory แล้วพิมพ์ y เพื่อไปต่อ (q ออก): ').lower()!='y': return
        p.mark(lid,'theory')
    if not p.get(lid)['practice']:
        print(f'เปิด Bash terminal อีกหน้าต่าง แล้ว cd "{p.workspace(lid)}"')
        if prompt('Step 2: ทำ Practice และตรวจผลเองแล้ว? [y/q]: ').lower()!='y': return
        p.mark(lid,'practice')
    if not p.get(lid)['lab']:
        while True:
            if prompt('Step 3: ทำ Lab แล้วพิมพ์ c เพื่อตรวจ (q ออก): ').lower()!='c': return
            p.mark(lid,'attempts'); ok,msg=check(l,p.workspace(lid),run_scripts=run_scripts); print(msg)
            if ok: p.mark(lid,'lab'); break
    if not p.get(lid)['quiz']:
        q=l['quiz']; choices=q['choices'][:]; random.shuffle(choices)
        while True:
            print('\nStep 4: '+q['question'])
            for i,c in enumerate(choices,1): print(f'{i}. {c}')
            ans=prompt('คำตอบ 1–3 (q ออก): ')
            if ans.lower()=='q': return
            if ans not in ('1','2','3'): continue
            p.mark(lid,'attempts')
            if choices[int(ans)-1]==q['answer']:
                print('ถูกต้อง: '+q['explanation']); p.mark(lid,'quiz'); break
            print('ยังไม่ถูก ลองทบทวน Theory แล้วตอบอีกครั้ง')
    print('Step 5: บันทึกความคืบหน้าแล้ว ✓')
    status(p)

def main():
    parser=argparse.ArgumentParser(description='Linux Academy — local CLI')
    subs=parser.add_subparsers(dest='cmd')
    subs.add_parser('status'); subs.add_parser('list'); subs.add_parser('export')
    proj=subs.add_parser('project',help='บันทึกผล VM project ที่ตรวจด้วยตนเอง'); proj.add_argument('id',type=int,choices=range(1,9))
    for cmd in ('learn','show','check','next'):
        s=subs.add_parser(cmd)
        if cmd!='next': s.add_argument('id')
        if cmd in ('learn','check','next'): s.add_argument('--run-scripts',action='store_true',help='อนุญาตรัน script.sh ที่เขียนเอง (ไม่ใช่ sandbox)')
    a=parser.parse_args(); p=Progress()
    try:
        if a.cmd in (None,'status'): status(p)
        elif a.cmd=='list':
            for l in LESSONS: print(f'{"✓" if p.complete(l["id"]) else "·"} {l["id"]} | {LEVELS[l["level"]-1]} | {l["title"]}')
        elif a.cmd=='export':
            print(json.dumps({'lessons':{l['id']:p.get(l['id']) for l in LESSONS},'projects_self_verified':sorted(p.project_done())},ensure_ascii=False,indent=2))
        elif a.cmd=='project':
            if prompt(f'P{a.id:02}: ทำและตรวจทุกขั้นใน projects/README.md แล้วหรือไม่? [y/q]: ').lower()=='y':
                p.mark_project(a.id); print('บันทึกผลการตรวจด้วยตนเองแล้ว'); status(p)
        elif a.cmd=='next':
            l=next((l for l in LESSONS if not p.complete(l['id'])),None)
            if l: learn(l,p,a.run_scripts)
            else: print('เรียนครบแล้ว!')
        else:
            l=lesson_by_id(a.id)
            if a.cmd=='show': show(l,p)
            elif a.cmd=='learn': learn(l,p,a.run_scripts)
            else:
                p.mark(l['id'],'attempts'); ok,msg=check(l,p.workspace(l['id']),run_scripts=a.run_scripts); print(msg)
                if ok: p.mark(l['id'],'lab')
                else: raise SystemExit(1)
    except (KeyboardInterrupt,EOFError): print('\nออกจากบทเรียน: สถานะที่บันทึกไว้ยังคงอยู่')
    finally: p.close()
