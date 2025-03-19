import os
import pathspec  # Pastikan sudah menginstall: pip install pathspec


def load_gitignore_spec(root_dir):
    """
    Membaca file .gitignore dari root_dir dan membuat spesifikasi pengecualian
    menggunakan modul pathspec. Jika file .gitignore tidak ada, mengembalikan None.
    """
    gitignore_path = os.path.join(root_dir, ".gitignore")
    if os.path.exists(gitignore_path):
        with open(gitignore_path, "r", encoding="utf-8") as f:
            # Baca baris, abaikan baris kosong dan komentar
            lines = [
                line.rstrip()
                for line in f
                if line.strip() and not line.strip().startswith("#")
            ]
        spec = pathspec.PathSpec.from_lines("gitwildmatch", lines)
        return spec
    return None


def get_source_files(root_dir, spec):
    """
    Mencari semua file sumber dengan ekstensi .py dan .css secara rekursif dari root_dir,
    dengan pengecualian:
      - File bernama 'debug.py' (program ini) dan 'combined.py' (file output).
      - File atau folder yang sesuai dengan aturan di .gitignore.
      - Jika file berada dalam folder 'debug', hanya file dengan ekstensi .css yang akan disertakan.
    Mengembalikan daftar path file yang memenuhi kriteria.
    """
    source_files = []
    for dirpath, dirnames, filenames in os.walk(root_dir):
        # Tentukan path relatif direktori untuk pengecekan dengan spec
        rel_dirpath = os.path.relpath(dirpath, root_dir)
        if rel_dirpath == ".":
            rel_dirpath = ""
        # Filter folder: hapus folder yang di-ignore oleh .gitignore
        filtered_dirnames = []
        for d in dirnames:
            d_path = os.path.join(rel_dirpath, d) if rel_dirpath else d
            if spec and spec.match_file(d_path):
                continue
            filtered_dirnames.append(d)
        dirnames[:] = filtered_dirnames

        for filename in filenames:
            # Hanya pertimbangkan file dengan ekstensi .py atau .css
            if not (filename.endswith(".py") or filename.endswith(".css")):
                continue
            # Eksklusi file debug.py dan combined.py
            if filename in ["debug.py", "combined.py"]:
                continue
            full_path = os.path.join(dirpath, filename)
            rel_path = os.path.relpath(full_path, root_dir)
            # Jika file berada di dalam folder debug dan bukan file .css, lewati
            if rel_path.split(os.sep)[0] == "debug" and not filename.endswith(".css"):
                continue
            # Periksa dengan pathspec: jika file cocok dengan .gitignore, lewati
            if spec and spec.match_file(rel_path):
                continue
            source_files.append(full_path)
    return source_files


def build_tree(file_paths, root_dir):
    """
    Membangun struktur pohon (nested dictionary) dari daftar file,
    berdasarkan path relatif terhadap root_dir.
    """
    tree = {}
    for path in file_paths:
        rel = os.path.relpath(path, root_dir)
        parts = rel.split(os.sep)
        current = tree
        for part in parts:
            if part not in current:
                current[part] = {}
            current = current[part]
    return tree


def tree_to_string(tree, indent=""):
    """
    Mengonversi struktur pohon (nested dictionary) menjadi string terformat
    untuk menampilkan hierarki folder dan file.
    """
    result = ""
    for key in sorted(tree.keys()):
        if tree[key]:
            result += f"{indent}{key}/\n"
            result += tree_to_string(tree[key], indent + "    ")
        else:
            result += f"{indent}{key}\n"
    return result


def combine_files(file_list, output_file, root_dir):
    """
    Menggabungkan konten dari tiap file di file_list ke dalam satu file output_file.

    Output file akan diawali dengan header yang menjelaskan:
      - Deskripsi dan tujuan file combined.py.
      - Struktur folder dan daftar file sumber yang telah disusun secara otomatis.
      - Delimiter yang menandai awal dan akhir setiap file sumber.

    Dengan demikian, LLM atau pembaca manusia dapat dengan mudah memahami
    asal-usul dan struktur kode yang tergabung.
    """
    with open(output_file, "w", encoding="utf-8") as outfile:
        # Header utama penjelasan file combined.py
        outfile.write("# =====================================================\n")
        outfile.write("# FILE: combined.py\n")
        outfile.write("# DESKRIPSI:\n")
        outfile.write(
            "# File ini merupakan hasil penggabungan semua file sumber dari proyek ini,\n"
        )
        outfile.write(
            "# meliputi file Python (.py) dan file CSS (.css). File yang dikecualikan antara lain:\n"
        )
        outfile.write("#   - debug.py (file program penggabungan ini)\n")
        outfile.write("#   - combined.py (file output penggabungan)\n")
        outfile.write(
            "#   - File atau folder yang sesuai dengan aturan di .gitignore\n"
        )
        outfile.write("#\n")
        outfile.write("# TUJUAN:\n")
        outfile.write(
            "# Memudahkan analisis dan pemahaman struktur proyek oleh LLM (seperti ChatGPT, Llama, Claude, dll)\n"
        )
        outfile.write(
            "# dengan menampilkan asal-usul tiap bagian kode secara jelas melalui delimiter.\n"
        )
        outfile.write("# =====================================================\n\n")

        # Tampilkan struktur folder secara otomatis
        outfile.write("# =================== STRUKTUR FOLDER ===================\n")
        tree = build_tree(file_list, root_dir)
        tree_str = tree_to_string(tree)
        for line in tree_str.splitlines():
            outfile.write("# " + line + "\n")
        outfile.write("# =====================================================\n\n")

        # Daftar file sumber yang tergabung
        outfile.write("# =================== DAFTAR FILE =======================\n")
        for file in file_list:
            rel_path = os.path.relpath(file, root_dir)
            outfile.write("#   " + rel_path + "\n")
        outfile.write("# =====================================================\n\n")

        # Penggabungan konten tiap file dengan delimiter yang menandai asal file
        for file in file_list:
            rel_path = os.path.relpath(file, root_dir)
            outfile.write(f"# --- FILE: {rel_path} ---\n")
            try:
                with open(file, "r", encoding="utf-8") as infile:
                    content = infile.read()
                outfile.write(content)
            except Exception as e:
                outfile.write(f"# Gagal membaca file {rel_path}: {e}\n")
            outfile.write(f"\n# --- END FILE: {rel_path} ---\n\n")


def main():
    # Gunakan direktori kerja saat ini sebagai root proyek
    root_dir = os.getcwd()

    # Memuat spesifikasi .gitignore menggunakan pathspec
    spec = load_gitignore_spec(root_dir)

    # Mendapatkan file sumber (.py dan .css) yang tidak dikecualikan
    source_files = get_source_files(root_dir, spec)
    if not source_files:
        print("Tidak ditemukan file sumber (.py atau .css) untuk digabungkan.")
        return

    # Membuat folder 'debug' sebagai folder output (jika belum ada)
    output_dir = os.path.join(root_dir, "debug")
    os.makedirs(output_dir, exist_ok=True)

    output_file = os.path.join(output_dir, "combined.py")
    combine_files(source_files, output_file, root_dir)
    print("Berhasil membuat file gabungan di:", output_file)


if __name__ == "__main__":
    main()
