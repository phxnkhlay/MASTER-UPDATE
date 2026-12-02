
# ==========================
# TARGET FILES (dinamis per bulan/tahun)
# ==========================
def generate_target_files(
    month_name: str = "JANUARI",
    year: int = 2027,
    prefix: str = "MP",
) -> list[str]:
    """
    Menghasilkan OA01<BULAN><TAHUN> ... OA<DD><BULAN><TAHUN> sesuai jumlah hari pada bulan-tahun.
    """
    month_name = month_name.upper()
    if month_name not in ID_MONTHS:
        raise ValueError(f"Bulan '{month_name}' tidak dikenal. Gunakan salah satu: {', '.join(ID_MONTHS.keys())}")

    month_num = ID_MONTHS[month_name]
    days_in_month = calendar.monthrange(year, month_num)[1]
    return [f"{prefix}{day:02d}{month_name}{year}" for day in range(1, days_in_month + 1)]

# ==========================
# UPDATE FILE PER ITEM
# ==========================
def update_single_file(g: Github, dest_file_path: str, base_content_no_footer: str, force_expired: bool | None = None) -> None:
    """
    force_expired: paksa expired (True) / paksa aktif (False) / None = auto by file name
    """
    repo = g.get_repo(DEST_REPO)
    expired_now = is_expired_by_name(dest_file_path) if force_expired is None else force_expired

    content_body = build_expired_playlist_block() if expired_now else base_content_no_footer
    new_content_with_footer = add_footer(content_body, dest_file_path, expired_now)

    print(f"\n🟦 Memproses file: {dest_file_path} (expired={expired_now})")

    try:
        contents = repo.get_contents(dest_file_path, ref=GIT_BRANCH)
        sha = contents.sha
        old_text = contents.decoded_content.decode("utf-8")
        old_no_footer = strip_footer(old_text)

        # Cek perubahan (tanpa footer)
        if old_no_footer.strip() == content_body.strip():
            print("➡️  Tidak ada perubahan, skip.")
            return

        print("✏️  Ada perubahan, memperbarui file...")
        repo.update_file(
            path=contents.path,
            message=COMMIT_MSG,
            content=new_content_with_footer,
            sha=sha,
            branch=GIT_BRANCH
        )
        print("✅ File berhasil di-update!")

    except GithubException as e:
        if getattr(e, "status", None) == 404:
            print("🆕 File belum ada, membuat baru...")
            repo.create_file(
                path=dest_file_path,
                message=COMMIT_MSG,
                content=new_content_with_footer,
                branch=GIT_BRANCH
            )
            print("✅ File baru berhasil dibuat.")
        else:
            print(f"❌ Error API GitHub: {e}")
    except Exception as e:
        print(f"❌ Error tak terduga: {e}")

# ==========================
# MAIN
# ==========================
def main():
    if not GITHUB_TOKEN:
        print("❌ Error: environment variable GITHUB_PAT belum diatur.")
        return

    g = Github(GITHUB_TOKEN)
    repo = g.get_repo(DEST_REPO)

    # Opsional: hormati marker global?
    if HONOR_MARKER_EVEN_BEFORE_EXPIRY and repo_has_marker(repo):
        print(f"⛔ Ditemukan marker {SYNC_DISABLED_MARKER}. Auto sync dimatikan untuk semua file.")
        force_expired = True
        base_no_footer = ""
    else:
        src = get_source_content()
        if src is None:
            print("❌ Gagal ambil sumber. Stop.")
            return
        base_no_footer = strip_footer(src)
        force_expired = None  # auto per-file

    # Proses semua file target
    target_files = generate_target_files(month_name="JULI", year=2027, prefix="JL")
    print(f"\n📁 Daftar file target ({len(target_files)}):")
    print(target_files)
 
    for idx, dest_file_path in enumerate(target_files, start=1):
        print(f"\n({idx}/{len(target_files)}) Mulai update {dest_file_path}...")
        update_single_file(g, dest_file_path, base_no_footer, force_expired=force_expired)
        pytime.sleep(SLEEP_BETWEEN_COMMITS_SEC)

    print("\n🎯 Semua file selesai diproses!")

if __name__ == "__main__":
    main()
