import os
import time
import threading
import subprocess
import random
import msvcrt
import shutil
from colorama import Fore, Back, Style, init

init(autoreset=True)

BASE_PATH = os.path.dirname(os.path.abspath(__file__))
CWD = BASE_PATH

is_playing = False
repeat_mode = False
paused = False
current_track = None
ps_process = None
history_cmds = []
play_thread = None

BARS = ["▁", "▂", "▃", "▄", "▅", "▆", "▇", "█"]
COLORS = [Fore.RED, Fore.YELLOW, Fore.GREEN, Fore.CYAN, Fore.BLUE, Fore.MAGENTA]


def log(cmd):
    history_cmds.append(cmd)


def clear():
    os.system("cls")
    main()

def print_success(msg):
    print(f"{Fore.GREEN}[+] {msg}{Style.RESET_ALL}")


def print_error(msg):
    print(f"{Fore.RED}[-] {msg}{Style.RESET_ALL}")


def print_info(msg):
    print(f"{Fore.CYAN}[i] {msg}{Style.RESET_ALL}")


def print_warning(msg):
    print(f"{Fore.YELLOW}[~] {msg}{Style.RESET_ALL}")


def pwd():
    print(f"{Fore.CYAN}{CWD}{Style.RESET_ALL}")


def where():
    pwd()


def ls():
    try:
        items = os.listdir(CWD)
    except PermissionError:
        print_error("Pas de permission pour lire ce dossier")
        return
    
    if not items:
        print_warning("empty as hell")
        return
    
    dirs = [i for i in items if os.path.isdir(os.path.join(CWD, i))]
    files = [i for i in items if os.path.isfile(os.path.join(CWD, i))]
    
    for d in sorted(dirs):
        print(f" {Fore.BLUE}[DIR]  {d}{Style.RESET_ALL}")
    for f in sorted(files):
        ext = os.path.splitext(f)[1].lower()
        if ext == ".mp3":
            print(f" {Fore.MAGENTA}[MP3]  {f}{Style.RESET_ALL}")
        else:
            print(f" {Fore.WHITE}[FILE] {f}{Style.RESET_ALL}")


def tree(path=None, depth=0, prefix=""):
    if path is None:
        path = CWD
    if depth > 2:
        return
    
    try:
        items = sorted(os.listdir(path))
    except PermissionError:
        return
    
    for i, item in enumerate(items):
        is_last = i == len(items) - 1
        connector = "└─" if is_last else "├─"
        p = os.path.join(path, item)
        
        if os.path.isdir(p):
            print(f"{Fore.CYAN}{prefix}{connector} [DIR] {item}{Style.RESET_ALL}")
            extension = "   " if is_last else "│  "
            tree(p, depth + 1, prefix + extension)
        else:
            ext = os.path.splitext(item)[1].lower()
            if ext == ".mp3":
                print(f"{Fore.MAGENTA}{prefix}{connector} [MP3] {item}{Style.RESET_ALL}")
            else:
                print(f"{Fore.WHITE}{prefix}{connector} {item}{Style.RESET_ALL}")


def cd(p):
    global CWD
    np = os.path.abspath(os.path.join(CWD, p))
    if os.path.isdir(np):
        CWD = np
        print_success(f"Déplacé vers: {CWD}")
    else:
        print_error("nope")


def back():
    cd("..")


def sound_animation():
    while is_playing:
        bars = " ".join(f"{random.choice(COLORS)}{random.choice(BARS)}" for _ in range(8))
        
        if paused:
            tag = f"{Fore.YELLOW}[PAUSED]"
        elif repeat_mode:
            tag = f"{Fore.MAGENTA}[REPEAT]"
        else:
            tag = f"{Fore.GREEN}[VIBING]"
        
        print(f"\r{Fore.WHITE}now playing {Fore.CYAN}{current_track} {tag} {bars}   {Style.RESET_ALL}", end="", flush=True)
        time.sleep(0.12)
    print()


def key_listener():
    global is_playing, paused
    while is_playing:
        if msvcrt.kbhit():
            k = msvcrt.getch()
            if k == b' ':
                stop()
            elif k == b'p':
                pause()
        time.sleep(0.05)


def play_once(path):
    global ps_process
    try:
        # Échapper les guillemets dans le chemin
        escaped_path = path.replace("'", "''")
        ps_process = subprocess.Popen(
            ["powershell", "-NoProfile", "-Command",
             f"Add-Type -AssemblyName presentationCore;"
             f"$p=New-Object system.windows.media.mediaplayer;"
             f"$p.Open([uri]'{escaped_path}');"
             f"$p.Play();"
             f"while($p.NaturalDuration.HasTimeSpan -eq $false){{Start-Sleep -Milliseconds 100}};"
             f"$duration=$p.NaturalDuration.TimeSpan.TotalSeconds;"
             f"Start-Sleep -Seconds $duration"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        ps_process.wait()
    except Exception as e:
        print_error(f"Erreur lecture: {e}")


def play(name, repeat=False):
    global is_playing, repeat_mode, current_track, paused, play_thread

    if is_playing:
        print_warning("already vibing")
        return

    path = os.path.join(CWD, name)
    if not os.path.isfile(path):
        print_error("ain't real")
        return

    is_playing = True
    repeat_mode = repeat
    paused = False
    current_track = name

    threading.Thread(target=sound_animation, daemon=True).start()
    threading.Thread(target=key_listener, daemon=True).start()

    def play_loop():
        global is_playing
        while is_playing:
            play_once(path)
            if not repeat_mode or not is_playing:
                break
        is_playing = False
    
    play_thread = threading.Thread(target=play_loop, daemon=True)
    play_thread.start()


def stop():
    global is_playing, repeat_mode, paused, ps_process
    is_playing = False
    repeat_mode = False
    paused = False
    if ps_process:
        try:
            ps_process.kill()
            ps_process = None
        except:
            pass
    print_info("Lecture arrêtée")


def pause():
    global paused, ps_process
    paused = not paused
    if ps_process:
        try:
            ps_process.kill()
            ps_process = None
        except:
            pass


def play_random():
    try:
        tracks = [f for f in os.listdir(CWD) if f.lower().endswith(".mp3")]
    except PermissionError:
        print_error("Pas de permission")
        return
    
    if not tracks:
        print_error("no heat to random")
        return
    selected = random.choice(tracks)
    print_info(f"Random selection: {selected}")
    play(selected)


def status():
    print(f"\n{Fore.CYAN}{'='*40}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}STATUS CHECK{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*40}{Style.RESET_ALL}")
    print(f"  playing: {Fore.GREEN if is_playing else Fore.RED}{is_playing}{Style.RESET_ALL}")
    print(f"  paused: {Fore.YELLOW if paused else Fore.GREEN}{paused}{Style.RESET_ALL}")
    print(f"  repeat: {Fore.MAGENTA if repeat_mode else Fore.GREEN}{repeat_mode}{Style.RESET_ALL}")
    if current_track:
        print(f"  track: {Fore.CYAN}{current_track}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*40}{Style.RESET_ALL}\n")


def create(name):
    path = os.path.join(CWD, name)
    if os.path.exists(path):
        print_error("already exists")
        return
    try:
        open(path, "x", encoding="utf-8").close()
        print_success(f"created {name}")
    except Exception as e:
        print_error(f"Erreur création: {e}")


def openf(name):
    path = os.path.join(CWD, name)
    if not os.path.exists(path):
        print_error("can't find shi")
        return
    try:
        os.startfile(path)
        print_success(f"Ouverture de {name}")
    except Exception as e:
        print_error(f"Erreur ouverture: {e}")


def rm(name):
    path = os.path.join(CWD, name)
    if not os.path.exists(path):
        print_warning("already gone")
        return
    try:
        if os.path.isdir(path):
            shutil.rmtree(path)
        else:
            os.remove(path)
        print_success("deleted")
    except Exception as e:
        print_error(f"Erreur suppression: {e}")


def rename(a, b):
    try:
        src = os.path.join(CWD, a)
        dst = os.path.join(CWD, b)
        if not os.path.exists(src):
            print_error(f"{a} n'existe pas")
            return
        os.rename(src, dst)
        print_success("renamed")
    except Exception as e:
        print_error(f"nah it broke: {e}")


def copy(a, b):
    try:
        src = os.path.join(CWD, a)
        dst = os.path.join(CWD, b)
        if not os.path.exists(src):
            print_error(f"{a} n'existe pas")
            return
        if os.path.isdir(src):
            shutil.copytree(src, dst)
        else:
            shutil.copy(src, dst)
        print_success("copied")
    except Exception as e:
        print_error(f"nah it broke: {e}")


def move(a, b):
    try:
        src = os.path.join(CWD, a)
        dst = os.path.join(CWD, b)
        if not os.path.exists(src):
            print_error(f"{a} n'existe pas")
            return
        shutil.move(src, dst)
        print_success("moved")
    except Exception as e:
        print_error(f"nah it broke: {e}")


def cat(name):
    try:
        path = os.path.join(CWD, name)
        if not os.path.exists(path):
            print_error(f"{name} n'existe pas")
            return
        with open(path, encoding="utf-8") as f:
            content = f.read()
            print(f"\n{Fore.CYAN}{'─'*50}{Style.RESET_ALL}")
            print(f"{Fore.YELLOW}{name}{Style.RESET_ALL}")
            print(f"{Fore.CYAN}{'─'*50}{Style.RESET_ALL}")
            print(content)
            print(f"{Fore.CYAN}{'─'*50}{Style.RESET_ALL}\n")
    except Exception as e:
        print_error(f"can't read: {e}")


def append(name, text):
    try:
        path = os.path.join(CWD, name)
        with open(path, "a", encoding="utf-8") as f:
            f.write(text + "\n")
        print_success("Texte ajouté")
    except Exception as e:
        print_error(f"nah it broke: {e}")


def wipe(name):
    try:
        path = os.path.join(CWD, name)
        if not os.path.exists(path):
            print_error(f"{name} n'existe pas")
            return
        open(path, "w", encoding="utf-8").close()
        print_success("wiped")
    except Exception as e:
        print_error(f"nah it broke: {e}")


def create_with_content(cmd):
    try:
        _, rest = cmd.split("create ", 1)
        filename, raw = rest.split(" with ", 1)
        filename = filename.strip()

        if raw.startswith("//") and raw.endswith("//"):
            raw = raw[2:-2]

        raw = raw.replace("¤", "\n")

        lines = []
        for l in raw.split("\n"):
            if l.strip().startswith("##"):
                lines.append(l.replace("##", "").upper())
            else:
                lines.append(l)
        text = "\n".join(lines)

        while "**" in text:
            a = text.find("**")
            b = text.find("**", a + 2)
            if b == -1:
                break
            text = text[:a] + text[a + 2:b].upper() + text[b + 2:]

        while "~" in text:
            a = text.find("~")
            b = text.find("~", a + 1)
            if b == -1:
                break
            text = text[:a] + "_" + text[a + 1:b] + "_" + text[b + 1:]

        while "*" in text:
            a = text.find("*")
            b = text.find("*", a + 1)
            if b == -1:
                break
            text = text[:a] + "*" + text[a + 1:b] + "*" + text[b + 1:]

        path = os.path.join(CWD, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

        print_success(f"file created with soul: {filename}")

    except ValueError as e:
        print_error("Format: create <filename> with //<contenu>//")
    except Exception as e:
        print_error(f"nah it broke: {e}")


def help_cmd():
    print(f"\n{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}COMMAND REFERENCE{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*50}{Style.RESET_ALL}\n")
    
    sections = [
        ("AUDIO", [
            ("play <file>", "play straight HEAT"),
            ("play <file> *repeat", "in repeat hooooo"),
            ("play *random", "random selection"),
            ("p", "pause/resume (pendant lecture)"),
            ("stop", "stop playback"),
            ("status", "check status"),
            ("espace", "stop (pendant lecture)")
        ]),
        ("FILES", [
            ("ls / tree / pwd / where", "navigation stuff"),
            ("create <n>", "create empty file"),
            ("create <n> with //<text>//", "create with soul"),
            ("cat / append / wipe", "read/edit files"),
            ("open", "open with default app"),
            ("rm / rename / copy / move", "file operations")
        ]),
        ("NAV", [
            ("cd <dir> / back", "move around")
        ]),
        ("CORE", [
            ("clear / history / last", "utility"),
            ("help / exit", "this and quit")
        ])
    ]
    
    for title, commands in sections:
        print(f"{Fore.MAGENTA}{title}{Style.RESET_ALL}")
        for cmd, desc in commands:
            print(f"  {Fore.CYAN}{cmd:<30}{Style.RESET_ALL} {Fore.WHITE}{desc}{Style.RESET_ALL}")
        print()


def main():
    print(f"\n{Fore.MAGENTA}{'='*60}{Style.RESET_ALL}")
    print(f"{Fore.RED}  ███████╗██╗     ██╗███╗   ███╗███████╗")
    print(f"{Fore.LIGHTRED_EX}  ██╔════╝██║     ██║████╗ ████║██╔════╝")
    print(f"{Fore.YELLOW}  ███████╗██║     ██║██╔████╔██║█████╗  ")
    print(f"{Fore.GREEN}  ╚════██║██║     ██║██║╚██╔╝██║██╔══╝  ")
    print(f"{Fore.CYAN}  ███████║███████╗██║██║ ╚═╝ ██║███████╗")
    print(f"{Fore.BLUE}  ╚══════╝╚══════╝╚═╝╚═╝     ╚═╝╚══════╝{Style.RESET_ALL}")
    print(f"{Fore.MAGENTA}{'='*60}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}  yo slime{Style.RESET_ALL}")
    print(f"{Fore.GREEN}  type {Fore.CYAN}help{Fore.GREEN} if u lost{Style.RESET_ALL}")
    print(f"{Fore.MAGENTA}{'='*60}{Style.RESET_ALL}\n")

    while True:
        try:
            prompt = f"{Fore.MAGENTA}>{Fore.CYAN}>{Fore.GREEN}> {Style.RESET_ALL}"
            cmd = input(prompt).strip()
            
            if not cmd:
                continue
                
            log(cmd)

            if cmd == "exit":
                stop()
                print_success("peace out")
                break
            elif cmd == "help":
                help_cmd()
            elif cmd == "clear":
                clear()
            elif cmd in ("pwd", "where"):
                pwd()
            elif cmd == "ls":
                ls()
            elif cmd == "tree":
                print("_____NAVI_____")
                tree()
            elif cmd.startswith("cd "):
                cd(cmd[3:].strip())
            elif cmd == "back":
                back()
            elif cmd == "play *random":
                play_random()
            elif cmd.startswith("play "):
                filename = cmd.replace("play", "").replace("*repeat", "").strip()
                play(filename, "*repeat" in cmd)
            elif cmd == "pause":
                pause()
            elif cmd == "resume":
                if current_track:
                    play(current_track, repeat_mode)
                else:
                    print_error("no track to resume")
            elif cmd == "stop":
                stop()
            elif cmd == "status":
                status()
            elif cmd.startswith("create ") and " with " in cmd:
                create_with_content(cmd)
            elif cmd.startswith("create "):
                create(cmd[7:].strip())
            elif cmd.startswith("open "):
                openf(cmd[5:].strip())
            elif cmd.startswith("rm "):
                rm(cmd[3:].strip())
            elif cmd.startswith("rename "):
                parts = cmd.split(maxsplit=2)
                if len(parts) == 3:
                    rename(parts[1], parts[2])
                else:
                    print_error("Format: rename <ancien> <nouveau>")
            elif cmd.startswith("copy "):
                parts = cmd.split(maxsplit=2)
                if len(parts) == 3:
                    copy(parts[1], parts[2])
                else:
                    print_error("Format: copy <source> <destination>")
            elif cmd.startswith("move "):
                parts = cmd.split(maxsplit=2)
                if len(parts) == 3:
                    move(parts[1], parts[2])
                else:
                    print_error("Format: move <source> <destination>")
            elif cmd.startswith("cat "):
                cat(cmd[4:].strip())
            elif cmd.startswith("append "):
                parts = cmd.split(maxsplit=2)
                if len(parts) == 3:
                    append(parts[1], parts[2])
                else:
                    print_error("Format: append <fichier> <texte>")
            elif cmd.startswith("wipe "):
                wipe(cmd[5:].strip())
            elif cmd == "history":
                for h in history_cmds:
                    print(f"{Fore.CYAN}{h}{Style.RESET_ALL}")
            elif cmd == "last":
                if len(history_cmds) > 1:
                    print(f"{Fore.CYAN}{history_cmds[-2]}{Style.RESET_ALL}")
                else:
                    print_warning("Aucune commande précédente")
            else:
                print_error('is he stupid ? type "help"')
                
        except KeyboardInterrupt:
            print(f"\n{Fore.YELLOW}nah use exit{Style.RESET_ALL}")
        except Exception as e:
            print_error(f"it broke: {e}")


if __name__ == "__main__":
    main()