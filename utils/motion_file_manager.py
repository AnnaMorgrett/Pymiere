import os

def append_motion_data(video_path: str, raw_data: list) -> None:
    """
    Menambahkan (append) data motion (frame, dx, dy) ke file .txt di subfolder 'scan'
    pada folder video. Jika file belum ada, fungsi ini akan membuat file baru beserta header-nya.
    
    Format file:
        frame,dx,dy
        0,0.0,0.0
        1,1.2,-0.4
        ...
    """
    scan_folder = os.path.join(os.path.dirname(video_path), "scan")
    os.makedirs(scan_folder, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(video_path))[0]
    txt_path = os.path.join(scan_folder, f"{base_name}.txt")
    
    mode = "a" if os.path.exists(txt_path) else "w"
    with open(txt_path, mode, encoding="utf-8") as f:
        if mode == "w":
            f.write("frame,dx,dy\n")
        for (frame_index, dx, dy) in raw_data:
            f.write(f"{frame_index},{dx},{dy}\n")

def load_motion_data(video_path: str) -> dict:
    """
    Membaca data motion dari file .txt di subfolder 'scan' pada folder video.
    Mengembalikan dictionary dengan format {frame: (dx, dy)}.
    Jika file tidak ditemukan, mengembalikan dictionary kosong.
    """
    scan_folder = os.path.join(os.path.dirname(video_path), "scan")
    base_name = os.path.splitext(os.path.basename(video_path))[0]
    txt_path = os.path.join(scan_folder, f"{base_name}.txt")

    if not os.path.exists(txt_path):
        return {}

    data_dict = {}
    with open(txt_path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()
        # Lewati header "frame,dx,dy"
        for line in lines[1:]:
            parts = line.split(",")
            if len(parts) == 3:
                try:
                    frame = int(parts[0])
                    dx = float(parts[1])
                    dy = float(parts[2])
                    data_dict[frame] = (dx, dy)
                except ValueError:
                    continue
    return data_dict
