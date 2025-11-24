import tkinter as tk
from tkinter import messagebox, scrolledtext
from datetime import date, datetime
from collections import deque
from dataclasses import dataclass
from typing import List, Deque, Optional, Tuple

# ---------- Warna / Styling ----------
BG_COLOR = "#d7e9f7"
CARD_COLOR = "#f0f7ff"
BUTTON_COLOR = "#a6c8ff"
BUTTON_ACTIVE = "#82b1ff"
TEXT_COLOR = "#003b73"
FONT_TITLE = ("Helvetica", 14, "bold")
FONT_LABEL = ("Helvetica", 10)
FONT_ENTRY = ("Helvetica", 11)

# ---------- Data class untuk menyimpan hasil pemeriksaan ----------
@dataclass
class Pemeriksaan:
    nama: Optional[str]              # optional nama (bisa kosong)
    tanggal_lahir: date
    umur_tahun: int
    umur_bulan: int
    umur_hari: int
    batas_minimal: int
    layak: bool
    timestamp: datetime

    def ringkasan(self) -> str:
        status = "LAYAK" if self.layak else "TIDAK LAYAK"
        return (f"[{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}] "
                f"{'Nama: ' + self.nama + ' | ' if self.nama else ''}"
                f"TglLahir: {self.tanggal_lahir.isoformat()} | "
                f"Umur: {self.umur_tahun}th {self.umur_bulan}bl {self.umur_hari}hr | "
                f"Batas: {self.batas_minimal} | Status: {status}")

# ---------- Class utama: AgeChecker ----------
class AgeChecker:
    def __init__(self):
        # struktur data dasar
        self.riwayat: List[Pemeriksaan] = []           # array/list -> menyimpan semua pemeriksaan
        self.stack_undo: List[Pemeriksaan] = []        # stack untuk undo (LIFO)
        self.queue_antrian: Deque[Pemeriksaan] = deque()  # queue untuk antrian (FIFO)

    # fungsi pembantu: hitung umur (tahun, bulan, hari)
    def hitung_umur_detail(self, lahir: date, hari_ini: Optional[date] = None) -> Tuple[int,int,int]:
        if hari_ini is None:
            hari_ini = date.today()
        # hitung dasar
        tahun = hari_ini.year - lahir.year
        bulan = hari_ini.month - lahir.month
        hari = hari_ini.day - lahir.day

        if hari < 0:
            # pinjam dari bulan sebelumnya
            prev_month = (date(hari_ini.year, hari_ini.month, 1) - datetime.timedelta(days=1)).day \
                if hasattr(datetime, "timedelta") else (date(hari_ini.year, hari_ini.month, 1) - (date.today() - date.today())).day
            # fallback sederhana (cek aman) -> kita gunakan 30 sebagai pendekatan, tapi kita tidak akan sampai sini biasanya
            hari += 30
            bulan -= 1
        if bulan < 0:
            bulan += 12
            tahun -= 1
        return tahun, bulan, hari

    # versi lebih stabil tanpa bergantung pada tricky timedelta di branch di atas
    def hitung_umur(self, lahir: date, hari_ini: Optional[date] = None) -> Tuple[int,int,int]:
        if hari_ini is None:
            hari_ini = date.today()

        tahun = hari_ini.year - lahir.year
        bulan = hari_ini.month - lahir.month
        hari = hari_ini.day - lahir.day

        if hari < 0:
            # ambil jumlah hari dari bulan sebelumnya
            # cari tanggal 1 bulan sekarang lalu kurangi 1 hari => dapatkan last day (but we avoid datetime.timedelta in odd way)
            from calendar import monthrange
            prev_year = hari_ini.year if hari_ini.month > 1 else hari_ini.year - 1
            prev_month = hari_ini.month - 1 if hari_ini.month > 1 else 12
            last_day_prev_month = monthrange(prev_year, prev_month)[1]
            hari += last_day_prev_month
            bulan -= 1

        if bulan < 0:
            bulan += 12
            tahun -= 1

        return tahun, bulan, hari

    # cek kelayakan berdasarkan umur tahun dan batas minimal
    def cek_kelayakan(self, umur_tahun: int, batas: int) -> bool:
        return umur_tahun >= batas

    # proses pemeriksaan (buat object Pemeriksaan dan simpan ke riwayat + stack)
    def proses_pemeriksaan(self, nama: Optional[str], lahir: date, batas: int) -> Pemeriksaan:
        tahun, bulan, hari = self.hitung_umur(lahir)
        layak = self.cek_kelayakan(tahun, batas)
        pemeriksaan = Pemeriksaan(
            nama=nama.strip() if nama else None,
            tanggal_lahir=lahir,
            umur_tahun=tahun,
            umur_bulan=bulan,
            umur_hari=hari,
            batas_minimal=batas,
            layak=layak,
            timestamp=datetime.now()
        )
        # simpan ke riwayat (list) dan stack undo
        self.riwayat.append(pemeriksaan)
        self.stack_undo.append(pemeriksaan)
        return pemeriksaan

    # enqueue -> masukkan pemeriksaan (tanpa memproses umur dulu) ke antrian (kita simulasikan memproses nanti)
    def enqueue_pemeriksaan(self, nama: Optional[str], lahir: date, batas: int) -> None:
        # kita simpan draft pemeriksaan (umur dihitung waktu proses)
        tahun, bulan, hari = self.hitung_umur(lahir)
        layak = self.cek_kelayakan(tahun, batas)
        pemeriksaan = Pemeriksaan(
            nama=nama.strip() if nama else None,
            tanggal_lahir=lahir,
            umur_tahun=tahun,
            umur_bulan=bulan,
            umur_hari=hari,
            batas_minimal=batas,
            layak=layak,
            timestamp=datetime.now()
        )
        self.queue_antrian.append(pemeriksaan)

    # dequeue -> proses item berikutnya di antrian
    def dequeue_and_proses(self) -> Optional[Pemeriksaan]:
        if not self.queue_antrian:
            return None
        item = self.queue_antrian.popleft()
        # saat memproses antrian, kita juga menaruh ke riwayat dan stack undo
        self.riwayat.append(item)
        self.stack_undo.append(item)
        return item

    # undo terakhir -> pop dari stack dan hapus dari riwayat
    def undo_terakhir(self) -> Optional[Pemeriksaan]:
        if not self.stack_undo:
            return None
        last = self.stack_undo.pop()
        # hapus instance terakhir yang sama dari riwayat (carilah berdasarkan timestamp)
        for i in range(len(self.riwayat)-1, -1, -1):
            if self.riwayat[i].timestamp == last.timestamp:
                self.riwayat.pop(i)
                break
        return last

    # helper melihat riwayat sebagai list string
    def get_riwayat_strings(self) -> List[str]:
        return [p.ringkasan() for p in self.riwayat]

    # helper melihat antrian sebagai list string
    def get_queue_strings(self) -> List[str]:
        return [p.ringkasan() for p in list(self.queue_antrian)]

# ---------- GUI ----------
class AgeCheckerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistem Pemeriksa Kelayakan Usia - Versi PRO")
        self.root.configure(bg=BG_COLOR)
        self.root.geometry("760x520")
        self.app = AgeChecker()  # instance OOP utama

        # Frame utama kiri (input + actions)
        left_frame = tk.Frame(root, bg=CARD_COLOR, bd=2, relief="ridge")
        left_frame.place(x=20, y=20, width=360, height=480)

        # Judul
        tk.Label(left_frame, text="Pemeriksa Kelayakan Usia (PRO)", font=FONT_TITLE,
                 bg=CARD_COLOR, fg=TEXT_COLOR).pack(pady=10)

        # Nama (opsional)
        tk.Label(left_frame, text="Nama (opsional):", font=FONT_LABEL, bg=CARD_COLOR, fg=TEXT_COLOR).pack()
        self.entry_nama = tk.Entry(left_frame, font=FONT_ENTRY, justify="center")
        self.entry_nama.pack(pady=4)

        # Tanggal Lahir
        tk.Label(left_frame, text="Tanggal Lahir (DD MM YYYY):", font=FONT_LABEL, bg=CARD_COLOR, fg=TEXT_COLOR).pack(pady=(8,0))
        row_frame = tk.Frame(left_frame, bg=CARD_COLOR)
        row_frame.pack(pady=4)
        self.entry_hari = tk.Entry(row_frame, width=5, font=FONT_ENTRY, justify="center")
        self.entry_bulan = tk.Entry(row_frame, width=5, font=FONT_ENTRY, justify="center")
        self.entry_tahun = tk.Entry(row_frame, width=8, font=FONT_ENTRY, justify="center")
        self.entry_hari.grid(row=0, column=0, padx=5)
        self.entry_bulan.grid(row=0, column=1, padx=5)
        self.entry_tahun.grid(row=0, column=2, padx=5)

        # Minimal usia
        tk.Label(left_frame, text="Minimal Usia (tahun):", font=FONT_LABEL, bg=CARD_COLOR, fg=TEXT_COLOR).pack(pady=(8,0))
        self.entry_batas = tk.Entry(left_frame, width=6, font=FONT_ENTRY, justify="center")
        self.entry_batas.insert(0, "17")
        self.entry_batas.pack(pady=4)

        # Buttons frame
        btn_frame = tk.Frame(left_frame, bg=CARD_COLOR)
        btn_frame.pack(pady=10)

        btn_check = tk.Button(btn_frame, text="Periksa Sekarang", bg=BUTTON_COLOR, fg="white",
                              activebackground=BUTTON_ACTIVE, command=self.action_periksa)
        btn_enqueue = tk.Button(btn_frame, text="Masukkan Antrian", bg=BUTTON_COLOR, fg="white",
                                activebackground=BUTTON_ACTIVE, command=self.action_enqueue)
        btn_process_queue = tk.Button(btn_frame, text="Proses Antrian", bg=BUTTON_COLOR, fg="white",
                                      activebackground=BUTTON_ACTIVE, command=self.action_process_queue)
        btn_undo = tk.Button(btn_frame, text="Undo Terakhir", bg=BUTTON_COLOR, fg="white",
                             activebackground=BUTTON_ACTIVE, command=self.action_undo)

        btn_check.grid(row=0, column=0, padx=6, pady=4)
        btn_enqueue.grid(row=0, column=1, padx=6, pady=4)
        btn_process_queue.grid(row=1, column=0, padx=6, pady=4)
        btn_undo.grid(row=1, column=1, padx=6, pady=4)

        # Info & Result
        tk.Label(left_frame, text="Hasil:", font=FONT_LABEL, bg=CARD_COLOR, fg=TEXT_COLOR).pack(pady=(8,0))
        self.lbl_hasil = tk.Label(left_frame, text="", bg=CARD_COLOR, fg=TEXT_COLOR, justify="left")
        self.lbl_hasil.pack(padx=6)

        # kanan: riwayat dan antrian
        right_frame = tk.Frame(root, bg=CARD_COLOR, bd=2, relief="ridge")
        right_frame.place(x=400, y=20, width=340, height=480)

        tk.Label(right_frame, text="Riwayat Pemeriksaan", font=FONT_LABEL, bg=CARD_COLOR, fg=TEXT_COLOR).pack(pady=(8,0))
        self.txt_riwayat = scrolledtext.ScrolledText(right_frame, width=38, height=12, wrap=tk.WORD, font=("Consolas",9))
        self.txt_riwayat.pack(padx=6)

        tk.Label(right_frame, text="Antrian (Queue)", font=FONT_LABEL, bg=CARD_COLOR, fg=TEXT_COLOR).pack(pady=(8,0))
        self.txt_queue = scrolledtext.ScrolledText(right_frame, width=38, height=8, wrap=tk.WORD, font=("Consolas",9))
        self.txt_queue.pack(padx=6)

        # tombol refresh/clear di kanan bawah
        bottom_frame = tk.Frame(right_frame, bg=CARD_COLOR)
        bottom_frame.pack(pady=8)
        tk.Button(bottom_frame, text="Refresh Tampilan", bg=BUTTON_COLOR, fg="white",
                  activebackground=BUTTON_ACTIVE, command=self.refresh_tampilan).grid(row=0, column=0, padx=8)
        tk.Button(bottom_frame, text="Clear Riwayat", bg=BUTTON_COLOR, fg="white",
                  activebackground=BUTTON_ACTIVE, command=self.clear_riwayat).grid(row=0, column=1, padx=8)

        # initial refresh
        self.refresh_tampilan()

    # util: ambil input dan validasi -> kembalikan (nama, date, batas) atau None jika error
    def ambil_input(self) -> Optional[Tuple[Optional[str], date, int]]:
        nama = self.entry_nama.get().strip()
        hari_s = self.entry_hari.get().strip()
        bulan_s = self.entry_bulan.get().strip()
        tahun_s = self.entry_tahun.get().strip()
        batas_s = self.entry_batas.get().strip()

        # validasi angka
        try:
            h = int(hari_s)
            m = int(bulan_s)
            y = int(tahun_s)
            b = int(batas_s)
        except ValueError:
            messagebox.showerror("Input Error", "Pastikan semua isian angka diisi (hari, bulan, tahun, batas).")
            return None

        # validasi range tanggal
        try:
            tgl_lahir = date(y, m, h)
        except Exception as e:
            messagebox.showerror("Input Error", f"Tanggal lahir tidak valid: {e}")
            return None

        if b < 0 or b > 120:
            messagebox.showerror("Input Error", "Batas usia minimal tidak valid.")
            return None

        return nama if nama else None, tgl_lahir, b

    # aksi periksa langsung
    def action_periksa(self):
        data = self.ambil_input()
        if data is None:
            return
        nama, tgl_lahir, batas = data
        pemeriksaan = self.app.proses_pemeriksaan(nama, tgl_lahir, batas)
        # tampilkan hasil ringkas di label dan messagebox
        hasil_teks = (f"Tanggal Lahir: {pemeriksaan.tanggal_lahir.isoformat()}\n"
                      f"Umur: {pemeriksaan.umur_tahun} tahun, {pemeriksaan.umur_bulan} bulan, {pemeriksaan.umur_hari} hari\n"
                      f"Status: {'LAYAK' if pemeriksaan.layak else 'TIDAK LAYAK'} (Batas {pemeriksaan.batas_minimal})")
        self.lbl_hasil.config(text=hasil_teks)
        messagebox.showinfo("Hasil Pemeriksaan", hasil_teks)
        self.refresh_tampilan()

    # aksi enqueue
    def action_enqueue(self):
        data = self.ambil_input()
        if data is None:
            return
        nama, tgl_lahir, batas = data
        self.app.enqueue_pemeriksaan(nama, tgl_lahir, batas)
        messagebox.showinfo("Antrian", "Data berhasil dimasukkan ke antrian.")
        self.refresh_tampilan()

    # proses antrian berikutnya
    def action_process_queue(self):
        item = self.app.dequeue_and_proses()
        if item is None:
            messagebox.showinfo("Antrian", "Tidak ada antrian untuk diproses.")
            return
        hasil_teks = (f"[Diproses dari Antrian]\nTanggal Lahir: {item.tanggal_lahir.isoformat()}\n"
                      f"Umur: {item.umur_tahun} tahun, {item.umur_bulan} bulan, {item.umur_hari} hari\n"
                      f"Status: {'LAYAK' if item.layak else 'TIDAK LAYAK'} (Batas {item.batas_minimal})")
        self.lbl_hasil.config(text=hasil_teks)
        messagebox.showinfo("Proses Antrian", hasil_teks)
        self.refresh_tampilan()

    # undo terakhir
    def action_undo(self):
        last = self.app.undo_terakhir()
        if last is None:
            messagebox.showinfo("Undo", "Tidak ada aksi yang bisa di-undo.")
            return
        messagebox.showinfo("Undo", f"Undo pemeriksaan:\n{last.ringkasan()}")
        self.refresh_tampilan()

    # refresh tampilan riwayat & antrian
    def refresh_tampilan(self):
        self.txt_riwayat.delete("1.0", tk.END)
        for s in self.app.get_riwayat_strings():
            self.txt_riwayat.insert(tk.END, s + "\n\n")

        self.txt_queue.delete("1.0", tk.END)
        for s in self.app.get_queue_strings():
            self.txt_queue.insert(tk.END, s + "\n\n")

    # clear riwayat sepenuhnya (confirm)
    def clear_riwayat(self):
        if messagebox.askyesno("Konfirmasi", "Hapus semua riwayat pemeriksaan?"):
            self.app.riwayat.clear()
            self.app.stack_undo.clear()
            self.refresh_tampilan()
            messagebox.showinfo("Clear", "Riwayat dihapus.")

# ---------- Jalankan App ----------
if __name__ == "__main__":
    root = tk.Tk()
    gui = AgeCheckerGUI(root)
    root.mainloop()