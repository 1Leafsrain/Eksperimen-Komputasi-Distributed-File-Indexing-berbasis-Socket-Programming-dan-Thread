import socket
import threading
import sys

# PENGGUNAAN: python p2p_node.py <IP_SAYA> <PORT_SAYA>
if len(sys.argv) < 3:
    print("Format salah! Gunakan: python p2p_node.py <IP_SAYA> <PORT_SAYA>")
    sys.exit()

MY_IP = sys.argv[1]
MY_PORT = int(sys.argv[2])

# WAJIB SAMA DI SEMUA NOTEBOOK
# Ganti IP di bawah ini dengan IP asli ke-3 notebook Anda
KNOWN_PEERS = [
    ('172.19.40.140', 5001),
    ('172.19.40.220', 5001),
    ('172.19.40.55', 5001)
]

# ── Tambahan: state global ──────────────────────────────────────
local_files    = []   # daftar file yang di-share node ini
search_counter = 0    # Percobaan 3: hitung pesan SEARCH yang diterima
lock = threading.Lock()
# ───────────────────────────────────────────────────────────────


def handle_client(conn, addr):
    """Fungsi untuk melayani request pencarian dari peer lain"""
    global search_counter
    try:
        data = conn.recv(1024).decode()

        # ── SEARCH ──────────────────────────────────────────────
        if data.startswith("SEARCH"):
            filename = data.split(":", 1)[1]

            with lock:
                search_counter += 1          # Percobaan 3: tambah counter

            print(f"\n[REQUEST] Peer {addr} mencari file: '{filename}'"
                  f"  (total SEARCH diterima: {search_counter})")

            # Cek apakah file ada di daftar lokal
            found = [f for f in local_files if filename.lower() in f.lower()]

            if found:
                conn.send(f"FOUND:{MY_IP}:{MY_PORT}:{','.join(found)}".encode())
                print(f"[MATCH]   File ditemukan: {found}")
            else:
                conn.send(f"NOT_FOUND:{MY_IP}:{MY_PORT}".encode())
                print(f"[INFO]    File '{filename}' tidak ada di node ini.")

        # ── REGISTER (opsional, dari menu) ──────────────────────
        elif data.startswith("REGISTER"):
            filename = data.split(":", 1)[1]
            with lock:
                if filename not in local_files:
                    local_files.append(filename)
            conn.send(b"OK")
            print(f"\n[REGISTER] File '{filename}' ditambahkan dari remote.")

    except Exception as e:
        print(f"[ERROR] handle_client: {e}")
    finally:
        conn.close()


def server_mode():
    """Menjalankan server agar node bisa menerima request"""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((MY_IP, MY_PORT))
    s.listen(5)
    print(f"[*] Node aktif di {MY_IP}:{MY_PORT}")
    while True:
        conn, addr = s.accept()
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()


def search_file(filename):
    """Mengirim request pencarian ke semua peer di KNOWN_PEERS"""
    print(f"\n[SEARCH] Broadcasting '{filename}' ke semua peer ...")
    for p_ip, p_port in KNOWN_PEERS:
        if p_ip == MY_IP and p_port == MY_PORT:
            continue
        try:
            c = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            c.settimeout(2)                          # fault tolerance
            c.connect((p_ip, p_port))
            c.send(f"SEARCH:{filename}".encode())
            response = c.recv(1024).decode()
            c.close()

            # Parse response
            if response.startswith("FOUND"):
                _, ip, port, files = response.split(":", 3)
                print(f"[RESPONSE] FOUND di {ip}:{port}  ->  file: {files}")
            else:
                _, ip, port = response.split(":", 2)
                print(f"[RESPONSE] NOT FOUND di {ip}:{port}")

        except socket.timeout:
            print(f"[ERROR] Peer {p_ip}:{p_port} timeout — mungkin mati.")
        except ConnectionRefusedError:
            print(f"[ERROR] Peer {p_ip}:{p_port} menolak koneksi.")
        except Exception as e:
            print(f"[ERROR] Peer {p_ip} tidak dapat dijangkau. ({e})")


def register_file(filename):
    """Menambahkan file ke daftar sharing lokal"""
    with lock:
        if filename not in local_files:
            local_files.append(filename)
            print(f"[REGISTER] '{filename}' ditambahkan ke daftar sharing.")
        else:
            print(f"[INFO] '{filename}' sudah ada dalam daftar.")


def list_files():
    """Menampilkan daftar file lokal dan statistik"""
    print("\n--- Daftar File yang Di-share ---")
    if not local_files:
        print("  (belum ada file)")
    for i, f in enumerate(local_files, 1):
        print(f"  {i}. {f}")
    print(f"\n  Node            : {MY_IP}:{MY_PORT}")
    print(f"  SEARCH diterima : {search_counter} pesan")


# ── Jalankan server di background ──────────────────────────────
threading.Thread(target=server_mode, daemon=True).start()

# ── Main Loop UI ───────────────────────────────────────────────
while True:
    print("\n--- P2P MENU ---")
    print(f"    Node: {MY_IP}:{MY_PORT}")
    cmd = input("1. Search File\n2. Register File\n3. Lihat File Lokal & Statistik\n4. Exit\nPilihan: ")

    if cmd == '1':
        fname = input("Masukkan nama file: ")
        search_file(fname)
    elif cmd == '2':
        fname = input("Nama file yang ingin di-share: ")
        register_file(fname)
    elif cmd == '3':
        list_files()
    elif cmd == '4':
        print("Node dimatikan.")
        break