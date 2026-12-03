# Practical projects — VM track (ภาษาไทย)

8 โครงงานต่อยอดจากบทเรียน 01–48: ทำใน Ubuntu Server 24.04 LTS VM ที่ใช้เฉพาะฝึก (2 vCPU, RAM 4 GB, disk 25 GB + disk ทดสอบตามโจทย์). ใช้ NAT หรือ host-only, ไม่ใช้ production หรือ VM ที่มีข้อมูลจริง. ตั้ง snapshot ก่อนแต่ละโครงงาน; คำสั่งที่มี sudo ต้องอ่านและเข้าใจก่อนรัน. ใช้บัญชี non-root; อย่ารัน Academy ด้วย sudo. การตรวจด้านล่างเป็นการตรวจโดยผู้เรียน ไม่รวมในคะแนนบทเรียน CLI; หลังตรวจครบแล้วใช้ `python3 -m linux_academy project 1` (แทนเลข project จริง) เพื่อบันทึกสถานะ self-verified. บันทึกหลักฐานในไฟล์ Markdown แยก ไม่เก็บ secret หรือ private key.

## P01 — File operations and log report (หลังบท 06)
**เป้าหมาย:** รับ log ดิบ สร้างรายงานแยกประเภท และ archive โดยไม่ทำลายต้นฉบับ.

```bash
mkdir -p ~/project01/{input,output}
cd ~/project01
printf 'INFO started\nWARN disk\nERROR timeout\nERROR connection\nINFO stopped\n' > input/app.log
```
1. ใช้ grep หา ERROR และ redirect ไป output/errors.txt
2. ใช้ awk เลือก field แรก, sort, uniq -c เพื่อสรุปจำนวนแต่ละระดับลง output/summary.txt
3. สร้าง archive ของ output พร้อม SHA256; แตกลง directory ใหม่แล้วเปรียบเทียบด้วย diff -r.
4. ตรวจ `wc -l output/errors.txt` ต้องได้ 2; summary ต้องมี INFO=2, WARN=1, ERROR=2. ต้นฉบับต้องยังอยู่.
**โจทย์เพิ่ม:** ชื่อไฟล์มีช่องว่าง; ทำอย่างไรให้ script รับ path ได้โดยไม่แตก argument?

## P02 — User / group และ shared directory (หลังบท 12)
**เป้าหมาย:** ให้ทีมแชร์ไฟล์โดย user นอกกลุ่มเข้าไม่ได้. ใช้ VM ใหม่เท่านั้น.

```bash
sudo groupadd academyteam
sudo useradd -m -s /bin/bash academyalice
sudo useradd -m -s /bin/bash academybob
sudo usermod -aG academyteam academyalice
sudo install -d -o root -g academyteam -m 2770 /srv/academyteam
sudo -u academyalice bash -c 'umask 007; echo hello > /srv/academyteam/note.txt'
ls -ld /srv/academyteam
ls -l /srv/academyteam/note.txt
sudo -u academybob cat /srv/academyteam/note.txt
```
คาดว่า Alice สร้างไฟล์ได้, group ของไฟล์เป็น academyteam; Bob ได้ Permission denied. เพิ่ม Bob เข้ากลุ่มด้วย usermod แล้วทดสอบ session ใหม่; ตรวจ `id academybob`. ทดลอง `setfacl` หลังติดตั้ง `acl`: ให้ Bob สิทธิ์อ่านเฉพาะไฟล์ในพื้นที่ที่ traverse ได้; ตรวจ effective mask ด้วย getfacl. อธิบายความต่าง setgid, ACL และ umask. Cleanup ด้วย revert snapshot.

## P03 — systemd service, logs และ storage (หลังบท 18)
**เป้าหมาย:** รัน service อัตโนมัติและวิเคราะห์ failure; backup/restore ไฟล์จริง.

```bash
sudo install -d -m 755 /srv/academy-web
printf 'academy\n' | sudo tee /srv/academy-web/index.html
sudo tee /etc/systemd/system/academy-web.service >/dev/null <<'UNIT'
[Unit]
Description=Academy local web
After=network.target
[Service]
Type=simple
DynamicUser=yes
WorkingDirectory=/srv/academy-web
ExecStart=/usr/bin/python3 -m http.server 18081 --bind 127.0.0.1
Restart=on-failure
NoNewPrivileges=yes
[Install]
WantedBy=multi-user.target
UNIT
sudo systemd-analyze verify /etc/systemd/system/academy-web.service
sudo systemctl daemon-reload
sudo systemctl enable --now academy-web
curl -fsS http://127.0.0.1:18081/
sudo journalctl -u academy-web -n 20 --no-pager
```
ตรวจ active/enabled และ response `academy`; ทำ backup `sudo tar -czf /tmp/academy-web.tar.gz -C /srv academy-web` แล้วแตกลง `mktemp -d` และเปรียบเทียบไฟล์ด้วย diff. ทำ failure โดยแก้ ExecStart ให้เป็น path ที่ไม่มีจริงใน VM; daemon-reload และ restart แล้วหาสาเหตุจาก journal; คืน config และ verify. หยุด service และ revert snapshot. **Storage extension:** เพิ่ม disk virtual เปล่า 2 GB แล้วใช้ `lsblk` ตรวจ serial/size ก่อนเลือก disk, ฝึกสร้าง partition ด้วย fdisk, filesystem ext4 ด้วย mkfs.ext4 และ mount ใน VM เท่านั้น. ไม่ให้คำสั่งเขียน disk แบบ fix /dev/sdX เพราะชื่อ device ขึ้นกับเครื่อง; ใช้ `lsblk`, `blkid`, `findmnt`, `df` ตรวจหลังแต่ละขั้น. ทำ LVM ใน disk ฝึกแยกต่างหากตามคู่มือ distro. ห้ามเลือก boot disk.

## P04 — Isolated network namespaces (หลังบท 24)
**เป้าหมาย:** สร้าง network lab จริงแบบไม่เปลี่ยน default route ของ VM. ต้องมี iproute2 และ iputils-ping.

```bash
sudo ip netns add ac-a
sudo ip netns add ac-b
sudo ip link add ac-va type veth peer name ac-vb
sudo ip link set ac-va netns ac-a
sudo ip link set ac-vb netns ac-b
sudo ip -n ac-a addr add 10.77.0.1/24 dev ac-va
sudo ip -n ac-b addr add 10.77.0.2/24 dev ac-vb
sudo ip -n ac-a link set lo up
sudo ip -n ac-b link set lo up
sudo ip -n ac-a link set ac-va up
sudo ip -n ac-b link set ac-vb up
sudo ip netns exec ac-a ping -c 2 10.77.0.2
sudo ip -n ac-a route
```
คาดว่า ping สำเร็จและมี connected route. ทำ failure ด้วย `sudo ip -n ac-b link set ac-vb down` จากนั้นตรวจ `ip -n ac-b link`, `ip -n ac-a neigh`; แก้ด้วย link up และ ping ซ้ำ. เพิ่ม HTTP server ใน namespace B ด้วย `sudo ip netns exec ac-b python3 -m http.server 18082 --bind 10.77.0.2` (อีก terminal; เฉพาะ VM); ใช้ `sudo ip netns exec ac-a curl -I http://10.77.0.2:18082/`. หยุด server ด้วย Ctrl+C ก่อน cleanup `sudo ip netns del ac-a; sudo ip netns del ac-b`. อธิบายว่าทำไม host มองไม่เห็น route ใน namespace.

## P05 — Backup automation and Ansible (หลังบท 30)
**เป้าหมาย:** เขียน Bash script ที่ทดสอบได้และ deploy directory แบบ idempotent.
1. สร้าง source ใน ~/project05, เขียน backup.sh รับ source และ target; ตรวจ argument, source directory, target directory; ใช้ `set -u`, `mktemp`, `trap`, `tar -czf`, `sha256sum` และตรวจ failure ทุกขั้น. อย่าเขียนทับ backup เดิมโดยไม่ตั้งใจ.
2. ทดสอบ input ที่ถูกต้อง, path มีช่องว่าง, source ไม่พบ, target เขียนไม่ได้ (non-root). ตรวจ exit status และไม่มีไฟล์ partial ค้าง. ทดสอบ restore และ diff.
3. ติดตั้ง Ansible ใน VM (`sudo apt update && sudo apt install ansible`), สร้าง playbook:

```yaml
- hosts: localhost
  connection: local
  gather_facts: false
  tasks:
    - name: Create managed folder
      ansible.builtin.file:
        path: "{{ lookup('env', 'HOME') }}/academy-managed"
        state: directory
        mode: '0750'
```

รัน `ansible-playbook -i localhost, playbook.yml --check` แล้วรันจริงสองครั้ง. ครั้งที่สองควร changed=0. ตรวจ `stat -c '%a' ~/academy-managed`. ใช้ Git เก็บ script และ test log ที่ไม่มี secret; สร้าง README อธิบาย rollback.

## P06 — SSH hardening and audit (หลังบท 36)
**เป้าหมาย:** ติดตั้ง SSH server และทดสอบ policy โดยไม่ lockout. ทำผ่าน VM console; ไม่เปิด port Internet.
1. ติดตั้ง `sudo apt install openssh-server auditd`; ตรวจ `systemctl status ssh`, `ss -lnt`.
2. สร้าง key ด้วย ssh-keygen จาก VM client อีกเครื่อง, ใช้ ssh-copy-id ให้ account non-root; ตรวจ fingerprint ของ server จาก console. ทดสอบ key login อีก session ด้วย `ssh -o BatchMode=yes user@VM_IP true` (แทน user และ IP จริง).
3. เก็บ config เดิมและ snapshot; ตั้ง `PermitRootLogin no` กับ `PasswordAuthentication no` ใน drop-in ที่เหมาะสม. ตรวจ effective config `sudo sshd -T` และ syntax `sudo sshd -t` ก่อน reload. ให้ session เดิมเปิดอยู่จน session ใหม่ผ่าน.
4. ทดสอบ key login ผ่านและ password-only login ถูกปฏิเสธ. ตรวจ `sudo journalctl -u ssh -n 30` และ `sudo ausearch -m USER_AUTH -ts recent` (ถ้ามี audit records).
5. เขียน security baseline: account access, patches, open ports, MAC status, logs, rollback. หากไม่ได้ผลให้คืน config ผ่าน console และ revert snapshot.

## P07 — Containerized web and monitoring (หลังบท 42)
**เป้าหมาย:** สร้าง container, publish เฉพาะ loopback, เก็บ log และตรวจ health. ใช้ Docker Engine ที่ติดตั้งจากคู่มือทางการใน VM; สิทธิ์ docker group เทียบได้กับสิทธิ์ root. ไม่เปิด daemon socket.

```bash
mkdir -p ~/project07 && cd ~/project07
printf 'Linux Academy\n' > index.html
cat > Dockerfile <<'DOCKER'
FROM nginx:alpine
COPY index.html /usr/share/nginx/html/index.html
DOCKER
sudo docker build -t academy-web:lab .
sudo docker run -d --name academy-web-lab -p 127.0.0.1:18083:80 academy-web:lab
curl -fsS http://127.0.0.1:18083/
sudo docker logs academy-web-lab
sudo docker stats --no-stream academy-web-lab
```
ตรวจ HTTP 200, response และ logs; stop container แล้ว curl ต้อง fail; start แล้วกลับมาใช้งานได้. เพิ่ม healthcheck ใน Compose, ทดลอง bind mount แบบ read-only และ named volume, ตรวจ `docker inspect`. ในงาน production ให้ pin image digest ที่ตรวจแล้ว ไม่ใช้ floating tag แบบ Lab. Cleanup `sudo docker rm -f academy-web-lab`; revert snapshot. **Monitoring extension:** เก็บ latency และ status 20 requests (curl -w), สรุป success rate; ออกแบบ alert และ SLO พร้อมเงื่อนไขที่ไม่แจ้งเตือนจาก spike ครั้งเดียว.

## P08 — Expert incident simulation (หลังบท 48)
**เป้าหมาย:** แก้ปัญหา CPU/process, port conflict และ recovery อย่างเป็นระบบ.
1. ใช้ P03 service และ snapshot ที่รู้ว่า healthy; หยุด service, เปิด Python HTTP server บน port เดิมจาก terminal ที่สอง, restart service. ตรวจ `systemctl status academy-web`, `journalctl -u academy-web`, `ss -lntp` และระบุ PID ของ process ที่สร้างเอง. หยุด server ตัวทดสอบด้วย Ctrl+C แล้ว restart service. ตรวจ response และ log.
2. เก็บ baseline `uptime; free -m; vmstat 1 3; iostat -xz 1 2` (ติดตั้ง sysstat). ทดลอง CPU workload เพียงหนึ่ง process เป็นเวลา 5 วินาทีด้วย `timeout 5s yes >/dev/null` ใน VM, เปรียบเทียบค่าระหว่าง workload และหลังหยุด. ไม่ stress disk หรือ memory ของ host.
3. ติดตั้ง strace แล้ว trace `strace -e trace=write -o trace.log /usr/bin/printf 'hello\n'`; อธิบาย return value ของ write. อ่าน `cat /proc/self/cgroup`, `lsns`, `systemd-cgls` และเชื่อมโยงกับ container.
4. Restore web files จาก backup P03 ลง staging, ตรวจ diff และ checksum ก่อน deploy. วัดเวลาที่ใช้จริงและเทียบกับ RTO ที่ตั้ง; ระบุ RPO จาก timestamp backup.
5. ส่งรายงาน: timeline UTC, impact, observations, hypotheses, root cause, remediation, rollback, verification และ prevention. ระบุชัดสิ่งใดที่ยังไม่ได้พิสูจน์.
