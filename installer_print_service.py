# installer_print_service.py
import os
import subprocess
import sys
import textwrap

# Caminhos
SCRIPTS_DIR = r"C:\Scripts"
SERVICE_FILENAME = "print_server_service.py"
SERVICE_PATH = os.path.join(SCRIPTS_DIR, SERVICE_FILENAME)
SERVICE_NAME = "PrintServer9100"          # nome interno do serviço

def run(cmd, check=True):
    print(f"> {cmd}")
    completed = subprocess.run(cmd, shell=True)
    if check and completed.returncode != 0:
        print(f"[erro] comando retornou código {completed.returncode}. Abortando.")
        sys.exit(1)

def ensure_dir(path):
    if not os.path.exists(path):
        os.makedirs(path)
        print(f"[i] Criado diretório: {path}")

def write_service_file(printer_name):
    # Conteúdo do serviço - com PRINTER_NAME embutido
    content = f'''\
    # Generated print_server_service.py
    import win32serviceutil
    import win32service
    import win32event
    import servicemanager
    import socket
    import win32print
    import threading

    PRINTER_NAME = r"{printer_name}"
    HOST = "0.0.0.0"
    PORT = 9100

    class PrintServerService(win32serviceutil.ServiceFramework):
        _svc_name_ = "{SERVICE_NAME}"
        _svc_display_name_ = "Print Server 9100 (Argox/Bematech)"
        _svc_description_ = "Recebe dados RAW via TCP:9100 e envia para a impressora USB configurada."

        def __init__(self, args):
            win32serviceutil.ServiceFramework.__init__(self, args)
            self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
            self.running = True

        def SvcStop(self):
            self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
            self.running = False
            win32event.SetEvent(self.hWaitStop)

        def SvcDoRun(self):
            servicemanager.LogInfoMsg("Print Server 9100 iniciado como serviço.")
            self.run()

        def handle_client(self, conn, addr):
            try:
                data = bytearray()
                while True:
                    chunk = conn.recv(4096)
                    if not chunk:
                        break
                    data.extend(chunk)
                conn.close()

                if not data:
                    return

                hPrinter = win32print.OpenPrinter(PRINTER_NAME)
                try:
                    job = win32print.StartDocPrinter(hPrinter, 1, ("Raw Job", None, "RAW"))
                    win32print.StartPagePrinter(hPrinter)
                    win32print.WritePrinter(hPrinter, data)
                    win32print.EndPagePrinter(hPrinter)
                    win32print.EndDocPrinter(hPrinter)
                finally:
                    win32print.ClosePrinter(hPrinter)
            except Exception as e:
                servicemanager.LogErrorMsg(f"Erro ao processar cliente: {{e}}")

        def run(self):
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind((HOST, PORT))
                sock.listen(5)
                servicemanager.LogInfoMsg(f"Servidor escutando {{HOST}}:{{PORT}}")

                while self.running:
                    conn, addr = sock.accept()
                    threading.Thread(target=self.handle_client, args=(conn, addr), daemon=True).start()
            except Exception as e:
                servicemanager.LogErrorMsg(f"Erro geral no servidor: {{e}}")

    if __name__ == '__main__':
        win32serviceutil.HandleCommandLine(PrintServerService)
    '''
    # escreve o arquivo com dedent para manter formatação correta
    content = textwrap.dedent(content)
    with open(SERVICE_PATH, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"[i] Arquivo de serviço gravado em: {SERVICE_PATH}")

def main():
    # 1) pedir nome da impressora
    printer_name = input("Digite o NOME exato da impressora (ex: argox_smo_pts) e pressione Enter: ").strip()
    if not printer_name:
        print("[erro] Nome da impressora inválido.")
        sys.exit(1)

    # 2) criar pasta
    ensure_dir(SCRIPTS_DIR)

    # 3) instalar pywin32 (se necessário)
    print("[i] Instalando dependências (pywin32)...")
    run(f'py -m pip install pywin32', check=True)

    # 4) escrever o arquivo do serviço com o nome informado
    write_service_file(printer_name)

    # 5) instalar o serviço
    print("[i] Instalando o serviço no Windows (requer privilégios de Administrador)...")
    run(f'py "{SERVICE_PATH}" install', check=True)

    # 6) permitir a porta 9100 no firewall
    print("[i] Criando regra de firewall (porta 9100 TCP)...")
    run(f'netsh advfirewall firewall add rule name="PrintServer9100" dir=in action=allow protocol=TCP localport=9100', check=False)

    # 7) iniciar o serviço
    print("[i] Iniciando o serviço...")
    run(f'py "{SERVICE_PATH}" start', check=True)

    print("\\n[i] Instalação concluída com sucesso!")
    print(f"[i] Serviço: {SERVICE_NAME}")
    print("[i] Para parar o serviço: py \"{0}\" stop".format(SERVICE_PATH))
    print("[i] Para remover o serviço: py \"{0}\" remove".format(SERVICE_PATH))

if __name__ == "__main__":
    main()
