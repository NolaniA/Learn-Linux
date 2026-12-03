# Linux Academy TH — Zero to Hero

หลักสูตรภาษาไทยสำหรับเรียน Linux ด้วยตนเองบนเครื่องจริง/VM: 8 ระดับ, 48 บท, 48 แบบฝึกแบบตรวจ artifact/evidence, 48 คำถาม และ 8 โครงงาน VM. ตัวแอปเป็น Terminal CLI ใช้ Python standard library และ SQLite; ไม่ต้องมี server/cloud/API key. เนื้อหาระดับ expert เป็นพื้นฐานเพื่อฝึกต่อ ไม่ใช่การรับรองความเชี่ยวชาญหรือใบประกาศ RHCE/LFCS.

## 1. ติดตั้ง

แนะนำ Ubuntu Server 24.04 LTS ใน VM ที่ snapshot ได้. WSL2 เหมาะกับ CLI และ Bash labs แต่ systemd, storage, KVM และ networking บางบทต่างจาก VM; macOS/Windows native ไม่ใช่ environment ที่รองรับ checker. ใช้ user ปกติ ไม่รัน CLI ด้วย sudo.

หลังสร้าง repository ของคุณและ push ไฟล์แล้ว:

```bash
git clone https://github.com/YOUR_USERNAME/linux-academy.git
cd linux-academy
```

หรือแตก ZIP แล้ว `cd linux-academy` (URL ข้างต้นเป็นตัวอย่าง ยังไม่มี remote ที่สร้างไว้).

```bash
sudo apt update
sudo apt install python3 python3-venv git man-db less vim nano iproute2 iputils-ping curl openssh-client procps util-linux
python3 -m linux_academy status
python3 -m linux_academy next
```

CLI ไม่ต้อง pip install. หากต้องการ command `linux-academy`:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
linux-academy next
```

บางบทต้องเพิ่ม package เมื่อถึงบทนั้น: `sudo apt install dnsutils acl rsync sysstat strace shellcheck ansible lvm2 mdadm auditd nftables tcpdump` (ไม่จำเป็นต้องติดตั้งทั้งหมดพร้อมกัน). Docker, KVM/libvirt และ SSH server ติดตั้งตาม project และคู่มือทางการ; อย่าเปิด service สู่ Internet. สำหรับ Fedora/RHEL ใช้ dnf และชื่อ package ที่ตรงกับ distro. ไม่ควรทดลอง firewall, partition, sudoers หรือ service config บน production.

## 2. เรียนแบบ Step-by-Step

```bash
python3 -m linux_academy list
python3 -m linux_academy learn 01
python3 -m linux_academy next
python3 -m linux_academy show 25
python3 -m linux_academy learn 25 --run-scripts
python3 -m linux_academy status
python3 -m linux_academy export > progress.json
```

`learn` แสดง Theory, Practice, Lab และ path workspace. เปิด terminal อีกหน้าต่าง `cd` ไปที่ path ที่แสดง; รันคำสั่ง practice ด้วย Bash, ทำโจทย์ แล้วกลับมา CLI กด `c` เพื่อตรวจ. ตอบ Quiz ทีละข้อด้วย 1–3; ถ้าผิดตอบใหม่ได้. `q` หรือ Ctrl+C เพื่อหยุดและเรียนต่อจาก step ที่ยังไม่ผ่านด้วย `next`. `check ID` ตรวจ lab และบันทึกผลเท่านั้น; `show ID` ไม่บันทึกว่าเรียนผ่าน. ใช้ `--run-scripts` เฉพาะ script ที่คุณเขียนเองและเข้าใจ ภายใน VM: checker รัน Bash ด้วยสิทธิ์ user จริง ไม่ได้ sandbox. ไม่ควรส่ง script ที่ไม่เชื่อถือเข้า checker. `next` แนะนำลำดับ แต่สามารถเลือกบทเองได้.

ตัวอย่างบท 01: รัน `uname -s > result.txt` ใน workspace ของบท แล้วกด c. Quiz จะสุ่มลำดับตัวเลือก. ระบบนับบทที่จบเมื่อ Theory, Practice, Lab และ Quiz ผ่านครบ.

## 3. การจัดเก็บ Progress

เก็บใน `~/.local/share/linux-academy/progress.sqlite3` และ Lab ใน `~/.local/share/linux-academy/labs/ID/`. เปลี่ยน path ได้ด้วย `export LINUX_ACADEMY_HOME="$HOME/my-academy-data"` ก่อนรัน CLI. ใช้ `export` เพื่อสร้าง JSON รายงาน (ยังไม่มี import); สำรอง database โดยปิด CLI ทั้งหมดก่อน copy. เก็บโฟลเดอร์ data ทั้งหมดหากต้องการย้าย workspace พร้อม progress. ห้าม commit ข้อมูลที่มี key, secret หรือข้อมูลส่วนตัว. ค่าความคืบหน้าเป็นการฝึก ไม่ใช่หลักฐานรับรองความสามารถ; บทที่ตรวจ exact/regex ตรวจข้อความที่ส่งมาเท่านั้น ไม่ได้พิสูจน์ว่ารันคำสั่งจริง. บท mode, archive, checksum, symlink และ script มีการตรวจ artifact/พฤติกรรมเพิ่มเติม. VM projects ใช้ manual verification; หลังตรวจทุกขั้นแล้วให้รัน `python3 -m linux_academy project 1` (เลือกเลข 1–8) เพื่อบันทึกสถานะที่ผู้เรียนยืนยันเองใน SQLite แยกจากคะแนนบทเรียน.

## 4. Roadmap

| Level | บท | Scope | Project |
|---|---|---|---|
| 1 | 01–06 | Terminal, file, pipe | Log report |
| 2 | 07–12 | User, permissions, process, package | Shared directory |
| 3 | 13–18 | systemd, logs, disks, backup | Service recovery |
| 4 | 19–24 | IP, DNS, SSH, firewall, HTTP | Network namespaces |
| 5 | 25–30 | Bash, regex, cron, Git, Ansible | Backup automation |
| 6 | 31–36 | sudo, ACL, MAC, audit | SSH hardening |
| 7 | 37–42 | Web, container, KVM, monitoring | Container web |
| 8 | 43–48 | Kernel, performance, tracing, DR | Incident simulation |

`curriculum/level-*/` มี Markdown แยกบท; `projects/README.md` มี 8 โครงงานพร้อมคำสั่งและ verification. แนะนำ 5–8 ชั่วโมง/สัปดาห์เป็นเวลา 16–24 สัปดาห์; ระยะเวลาจริงขึ้นกับพื้นฐานและเวลาทำ project.

## 5. GitHub

สร้าง repo ว่างชื่อ linux-academy ใน GitHub ของคุณ แล้ว:

```bash
git init
git add .
git commit -m "Initial Linux Academy TH"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/linux-academy.git
git push -u origin main
```

GitHub Actions รัน unit tests เมื่อ push/PR. ทดสอบเอง `python3 -m unittest discover -s tests -v`. แก้เนื้อหา runtime ใน `linux_academy/lessons.json`; Markdown เป็น snapshot ของเนื้อหา ควรอัปเดตให้สอดคล้องกัน. `pyproject.toml` ใช้สำหรับติดตั้ง package.

## 6. แหล่งศึกษาเพิ่มเติม

- Ubuntu Server: https://ubuntu.com/server/docs/
- Debian Reference: https://www.debian.org/doc/manuals/debian-reference/ch01
- GNU Bash: https://www.gnu.org/software/bash/manual/
- GNU Coreutils: https://www.gnu.org/software/coreutils/manual/
- Linux man pages: https://man7.org/linux/man-pages/
- Linux kernel: https://docs.kernel.org/
- systemd: https://www.freedesktop.org/software/systemd/man/latest/
- RHEL networking: https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/8/html-single/configuring_and_managing_networking/configuring_and_managing_networking
- Ansible: https://docs.ansible.com/
- Docker: https://docs.docker.com/engine/
- Prometheus: https://prometheus.io/docs/
- libvirt: https://libvirt.org/docs.html
