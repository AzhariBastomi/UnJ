# CLAUDE.md — Aturan Kerja Repo UnJ

Aturan wajib yang harus diikuti Claude di setiap sesi pada repo ini.

---

## 1. Versioning

Sumber tunggal versi: **`app/_constants.py` → `APP_VERSION`** (lihat nilainya langsung di file itu).
Format: `MAJOR.MINOR.PATCH`.

Di akhir sesi, nilai sendiri perubahan yang dibuat dan **naikkan versinya kalau memenuhi
kriteria di bawah** — tidak perlu tanya dulu. Langsung naikkan, lalu sebutkan alasannya
dalam satu baris.

| Naik ke | Kapan | Contoh di repo ini |
|---|---|---|
| **MAJOR** `2.0.0` | Breaking — yang lama berhenti jalan | schema DB / format `_steps.json` / struktur config berubah tidak kompatibel; command lama dihapus atau signature-nya diubah; sequence test lama gagal dijalankan |
| **MINOR** `1.2.0` | Fitur / fungsi baru, tetap kompatibel ke belakang | command atau ftm baru, mixin baru, field opsional baru di `TestItem`, dukungan device baru, panel UI baru, opsi config baru yang punya default |
| **PATCH** `1.1.1` | Perbaikan tanpa fitur baru | bugfix, tuning timeout/nilai, refactor internal, perbaikan log, docs, typo |

Aturan tambahan:

- **Satu sesi maksimum satu kenaikan.** Kalau dalam satu sesi ada fitur baru *dan* bugfix,
  ambil yang tertinggi saja (MINOR), jangan dua kali naik.
- MINOR naik → PATCH reset ke `0`. MAJOR naik → MINOR dan PATCH reset ke `0`.
- Kalau sesi hanya baca kode, diskusi, atau menjawab pertanyaan **tanpa mengedit file**:
  jangan naikkan versi, dan jangan buat `.bat`.
- Kalau ragu antara PATCH dan MINOR: ada kemampuan baru yang bisa dipakai user → MINOR.
  Tidak ada → PATCH.
- Versi baru ditulis ke `APP_VERSION`, dan file `app/_constants.py` ikut masuk daftar file
  yang di-commit.

---

## 2. Akhir sesi: buat `commit_session.bat`

Setiap sesi yang mengedit file diakhiri dengan menulis/menimpa **`commit_session.bat`** di
root repo. Nama filenya tetap, jadi selalu ketimpa sesi berikutnya (bukan menumpuk).

Isinya wajib memuat tiga hal:

1. **Daftar file yang diedit selama sesi itu** — satu `git add "<path>"` per file.
   Daftarnya hanya file yang benar-benar disentuh di sesi tersebut.
2. **Keterangan commit** — satu baris `TITLE` bergaya Conventional Commit
   (`feat:` / `fix:` / `refactor:` / `docs:` / `chore:`), lalu `LINE1..LINEn` berisi
   penjelasan per perubahan. Satu baris = satu perubahan nyata, sebut nama
   file/fungsinya. Bahasa Indonesia, sesuai gaya commit yang sudah ada.
3. **Perintah commit** — `git commit -F` dari file message sementara, plus `git tag`
   kalau versi naik.

File dokumentasi yang diperbarui sesuai aturan 5 (`docs/CHANGELOG.md` dan dokumen
terkait) wajib ikut masuk daftar `git add`.

### Nama branch (disesuaikan jenis perubahan)

Claude menentukan nama branch dari jenis perubahan sesi, menulisnya di variabel `BRANCH` pada
`.bat`, dan script (dijalankan user) yang membuatnya dengan `git checkout -b` dari branch aktif.
Claude sendiri tidak pernah menjalankan `git checkout`/`git branch` (aturan 3).

| Jenis (prefix TITLE) | Branch |
|---|---|
| `feat:` | `feature/<slug-singkat>` |
| `fix:` | `fix/<slug-singkat>` |
| `refactor:` / `chore:` | `chore/<slug-singkat>` |
| `docs:` | `docs/<slug-singkat>` |
| darurat di production (hanya kalau user bilang) | `hotfix/<slug-singkat>` |

- `<slug-singkat>` huruf kecil, pisah `-`, mis. `1sj-lcu`, `cl23-silent-mode`.
- Branch aktif sudah `feature/`/`fix/`/dst yang sama tujuannya: pakai itu, isi `BRANCH` sama
  dengan nama aktif (script tidak membuat ulang). Kalau user minta tetap di `development`: kosongkan `BRANCH`.
- Setelah commit: merge ke `development` (`--no-ff`) lalu `release_main.bat` (butuh di `development`).

### Yang TIDAK boleh ada di .bat

- **`git add -A` atau `git add .`** — dilarang. Di repo ini ada ratusan file yang
  terlihat *modified* padahal cuma beda line-ending (CRLF vs LF); `add -A` akan
  menyeret semuanya ke dalam commit. Selalu `git add` per file secara eksplisit.
- **`echo %LINE1%`** — dilarang. Isi baris yang memuat `>` / `<` / `|` / `&` (mis.
  `1.8.0 -> 1.8.1`) dibaca cmd sebagai redirect: pesan commit terpotong di situ dan
  muncul file sampah bernama `1.8.1` di root repo. Selalu pakai `echo !LINE1!` dengan
  `setlocal EnableDelayedExpansion` (sudah ada di template). Konsekuensinya karakter
  `!` tidak boleh dipakai di TITLE/LINE.
- **`git push`** — push tidak masuk script. Lihat aturan 3. Pengecualian hanya `release_main.bat` dan
  `push_all.bat` (dijalankan user, ada konfirmasi `y`, tanpa `--force`).

### Template

```bat
@echo off
setlocal EnableDelayedExpansion
cd /d %~dp0

:: ============================================================
::  Dibuat otomatis oleh Claude - sesi <YYYY-MM-DD HH:MM>
::  Versi: 1.1.0 -> 1.2.0  (MINOR: <alasan singkat>)
::  Branch: <feature/...>  (dibuat script dari branch aktif; kosong = branch aktif)
::
::  Script ini HANYA commit. Push dilakukan manual oleh user.
::  Periksa isinya dulu, lalu jalankan (double-click).
:: ============================================================

:: ---------- Keterangan commit ----------
set "TITLE=feat: <ringkasan satu baris>"
set "LINE1=- <file/fungsi>: <apa yang berubah dan kenapa>"
set "LINE2=- "
set "LINE3=- "
set "LINE4=- "
set "LINE5=- "

:: Kosongkan TAG kalau versi tidak naik
set "TAG=v1.2.0"

:: Branch sesuai jenis perubahan (lihat "Nama branch"). Kosongkan = commit di branch aktif
set "BRANCH=feature/<slug>"

:: ---------- File yang diedit sesi ini ----------
if exist .git\index.lock del /f .git\index.lock

if not "%BRANCH%"=="" (
    for /f "delims=" %%b in ('git branch --show-current') do set "CUR=%%b"
    if not "!CUR!"=="%BRANCH%" git checkout -b %BRANCH%
)

git add "app/_constants.py"
git add "<path/file/kedua>"
git add "<path/file/ketiga>"

:: ---------- Commit ----------
set MSG=%TEMP%\unj_commit_msg.txt
> "%MSG%" echo !TITLE!
>> "%MSG%" echo.
>> "%MSG%" echo !LINE1!
>> "%MSG%" echo !LINE2!
>> "%MSG%" echo !LINE3!
>> "%MSG%" echo !LINE4!
>> "%MSG%" echo !LINE5!

echo === Yang akan di-commit ===
git diff --cached --name-only
echo.

git commit -F "%MSG%"
del "%MSG%"

if not "%TAG%"=="" (
    git tag -a %TAG% -m "%TAG%"
    echo Tag dibuat: %TAG%
)

echo.
echo === Selesai (belum di-push) ===
git log --oneline -3
echo.
echo Untuk push, jalankan manual:
echo    git push origin %BRANCH%
if not "%TAG%"=="" echo    git push origin %TAG%
echo.
pause
```

---

## 3. Claude tidak commit, tidak push

Mutlak, tanpa pengecualian:

- Claude **tidak pernah** menjalankan `git commit`.
- Claude **tidak pernah** menjalankan `git push`.
- Claude juga tidak menjalankan `git tag`, `git reset --hard`, `git rebase`,
  `git checkout <branch>`, atau apa pun yang mengubah riwayat/branch.

Yang boleh dijalankan Claude hanya perintah **baca**: `git status`, `git diff`, `git log`,
`git show`, `git branch`, `git remote -v`.

Claude berhenti di titik "file `commit_session.bat` sudah siap". Keputusan untuk commit
dan push sepenuhnya milik user, dengan menjalankan script itu sendiri.

Kalau user minta Claude commit atau push secara langsung, ingatkan aturan ini dulu dan
minta konfirmasi eksplisit di pesan itu sebelum melakukannya.

---

## 4. Alur Git tim (GitHub Flow)

Panduan umum untuk user/tim. **Kalau bentrok dengan aturan 1-3, aturan 1-3 yang menang**
(contoh: `git add .`, commit, push, buat branch — semua itu tetap dilakukan user, bukan Claude).

**Alur harian:** sinkron (`git pull`) → buat branch per tugas → commit kecil dan sering →
push branch → buka Pull Request → review + CI lulus → merge → hapus branch.

- **Jangan commit langsung ke `main`.** `main` hanya menerima hasil rilis dari `development`.
  Repo ini dikerjakan sendiri, jadi PR tidak wajib: rilis lewat `release_main.bat`.
- **Satu branch = satu tujuan.** PR kecil lebih mudah di-review.
- Sering `git pull` / merge `main` ke branch kerja supaya tidak tertinggal jauh.
- Jangan pernah commit secret (password, API key, `.env`).
- Hindari `git push --force` ke branch bersama; kalau terpaksa pakai `--force-with-lease`.
- `git stash` kalau perlu pindah branch tapi kerjaan belum siap di-commit.

**Penamaan branch**

| Prefix | Kegunaan |
|---|---|
| `feature/` | Fitur baru |
| `fix/` | Perbaikan bug |
| `hotfix/` | Perbaikan darurat di production |
| `chore/` | Tugas rutin (dependency, config) |
| `docs/` | Dokumentasi |

**Commit:** Conventional Commits (`feat:` / `fix:` / `refactor:` / `docs:` / `chore:`),
bentuk perintah dan jelas — bukan "update", "fix bug", atau "asdf". Sama dengan format
`TITLE` di `commit_session.bat`.

**Release ke `main`:** `main` selalu siap rilis. Tag `vX.Y.Z` harus **sama dengan `APP_VERSION`**.
Alur: `commit_session.bat` (commit + tag di `development`) → `release_main.bat`.

`release_main.bat` mem-*fast-forward* `main` ke `development` lewat
`git push origin development:main` (tanpa `checkout`, tanpa `--force`), lalu push tag.
Syarat: sedang di `development` dan tag versi sudah ada (dari `commit_session.bat`).
Kalau `main` punya commit yang tidak ada di `development`, script me-merge `origin/main` ke
`development` dulu (batal otomatis kalau konflik).

**Dua remote:** `origin` = GitHub pribadi, `gitlab` = GitLab kantor. **Tag hanya dipush ke
GitHub (`origin`), tidak pernah ke `gitlab`.** `push_all.bat` mengirim branch aktif + tag ke
`origin`, dan branch saja ke `gitlab`. `release_main.bat` juga push ke `gitlab` (tanpa tag), tapi
`main` GitLab hanya di-update kalau riwayatnya nyambung (saat ini beda, jadi dilewati).

(Kalau suatu saat kerja tim: pakai PR `development` → `main` dengan *merge commit*.)

**Hotfix:** perbaiki di `development` (PATCH baru) → `release_main.bat`. Bila kerja tim: branch
`hotfix/<nama>` dari `main` → PR ke `main` → tag PATCH baru
(mis. `v1.8.1`). Merge juga ke `development` supaya perbaikannya tidak hilang.

**Checklist sebelum rilis**

- [ ] Test/CI lulus
- [ ] `APP_VERSION` sudah dinaikkan, `docs/CHANGELOG.md` diperbarui (aturan 5)
- [ ] Sudah dicoba di jig/staging
- [ ] Ada rencana rollback (deploy ulang tag sebelumnya)
- [ ] Tag dibuat dari commit yang benar-benar di-deploy

---

## 5. Dokumentasi wajib diperbarui setiap perubahan

Setiap sesi yang mengedit file **wajib** memperbarui dokumentasi di sesi yang sama,
supaya semua perubahan bisa dilacak tanpa membuka diff. Tidak perlu tanya dulu.

1. **`docs/CHANGELOG.md` — selalu.** Tambah entri baru di **paling atas**:

   ```markdown
   ## vX.Y.Z — YYYY-MM-DD
   - <file/fungsi>: <apa yang berubah dan kenapa>
   ```

   - Satu baris = satu perubahan nyata, isinya sama dengan `LINE1..LINEn` di
     `commit_session.bat`.
   - Versi tidak naik (aturan 1) → tulis di bawah judul `## Belum dirilis`, atau
     tambahkan ke entri versi yang sedang berjalan kalau tag-nya belum dibuat.
   - Sertakan juga perubahan tooling/dokumen (CLAUDE.md, `.bat`, docs).
2. **Dokumen terkait — kalau isinya tersentuh perubahan:**

   | Yang berubah | Dokumen yang diperbarui |
   |---|---|
   | Command CL23 baru, payload/panjang respon, ACK/NAK, timeout | `docs/CL23_Command_Reference.docx` |
   | Alur OTA / bootloader | `docs/CL23_OTA_Setup_Guide.docx` |
   | Alur join / keepalive | `docs/CL23_Join3_Flow_Keepalive_versi_detail.md` |
   | Sinkronisasi dengan SWM_Test_Scripts / firmware | laporan `docs/CL23_SWM_Sync_<tanggal>.md` |
| Command / jalur / suite 1SJ (`commands/1sj/`) | `docs/1SJ_Integration.md` |
   | Aturan kerja, git, `.bat` | `CLAUDE.md` |

   Edit `.docx` dalam format aslinya (jangan diganti `.md`).
3. Kalau sesi hanya baca/diskusi tanpa mengedit file, dokumentasi tidak disentuh
   (sama seperti aturan versi).

---

## Catatan kondisi repo

- **Branch aktif: `development`** (`origin/HEAD` menunjuk ke `main`). File lama
  `git_commit.bat` melakukan `git push origin main` — jangan dipakai selagi bekerja di
  `development`, karena targetnya salah branch.
- **Line-ending noise:** ratusan file tampil sebagai *modified* tapi isinya identik
  (`git diff --ignore-all-space` kosong). Selama ini belum dibereskan; selalu cek dengan
  `git diff --stat --ignore-all-space` sebelum menganggap sebuah file benar-benar berubah.
  Solusi permanennya menambahkan `.gitattributes` dengan `* text=auto eol=lf`, tapi itu
  perubahan tersendiri yang harus diminta user dulu.
- **Pesan commit v1.2.0–v1.8.1 terpotong** di baris yang memuat `->` (bug redirect
  `.bat` lama, lihat aturan 2). File sampah hasil bug itu sudah dihapus 2026-10-27.
- **`.git/index.lock`** kadang tertinggal dan bikin git menolak menulis. Setiap `.bat`
  yang dibuat harus menghapusnya lebih dulu (sudah ada di template).
- **Sinkron SWM_Test_Scripts terakhir: 7 Desember 2026** (sebelumnya 11 November 2026),
  lihat `docs/CL23_SWM_Sync_2026-12-07.md`. Cek ulang berkala: bandingkan command/payload
  di `commands/cl23/` dengan `SWM_Test_Scripts` (file berubah + versi `Assets/App`,
  `Assets/Bootloader`), tambahkan fitur/perbaikan baru, lalu tulis laporan
  `docs/CL23_SWM_Sync_<tanggal>.md` baru (aturan 5) — jangan menimpa yang lama.
