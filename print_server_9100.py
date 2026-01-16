# print_server_9100.py
import socket
import win32print
import threading

# === CONFIGURAÇÕES ===
PRINTER_NAME = r"ArgoxOS-2140"   # Nome exato da impressora
HOST = "0.0.0.0"              # Escutar em todas as interfaces
PORT = 9100                   # Porta padrão RAW (9100)
# =======================

def handle_client(conn, addr):
    """Recebe dados e envia para a impressora."""
    try:
        print(f"[+] Conexão recebida de {addr}")
        data = bytearray()
        while True:
            chunk = conn.recv(4096)
            if not chunk:
                break
            data.extend(chunk)
        conn.close()

        if not data:
            print("[-] Nenhum dado recebido.")
            return

        hPrinter = win32print.OpenPrinter(PRINTER_NAME)
        try:
            # Envia o trabalho em modo RAW
            job = win32print.StartDocPrinter(hPrinter, 1, ("Raw Job", None, "RAW"))
            win32print.StartPagePrinter(hPrinter)
            win32print.WritePrinter(hPrinter, data)
            win32print.EndPagePrinter(hPrinter)
            win32print.EndDocPrinter(hPrinter)
            print(f"[?] Job enviado para {PRINTER_NAME} ({len(data)} bytes)")
        finally:
            win32print.ClosePrinter(hPrinter)

    except Exception as e:
        print(f"[!] Erro: {e}")

def main():
    """Inicia o servidor TCP (porta 9100)."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((HOST, PORT))
        sock.listen(5)
        print(f"[i] Servidor de impressão rodando em {HOST}:{PORT}")
        print(f"[i] Enviando trabalhos para impressora: {PRINTER_NAME}")
        print("[i] Aguardando conexões...\n")

        while True:
            conn, addr = sock.accept()
            thread = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            thread.start()

    except PermissionError:
        print("[!] Permissão negada. Execute como administrador.")
    except Exception as e:
        print(f"[!] Erro geral: {e}")

if __name__ == "__main__":
    main()
