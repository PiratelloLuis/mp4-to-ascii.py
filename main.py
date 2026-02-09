import cv2
import os
import time
import subprocess
import threading
import shutil

ASCII_CHARS = " .:-=+*#%@"

def get_terminal_size():
    size = shutil.get_terminal_size()
    return size.columns, size.lines


def extract_audio(video_path, audio_output_path):
    print(f"Extraindo áudio de '{video_path}'...")
    
    try:
        command = [
            'ffmpeg', '-i', video_path,
            '-vn',
            '-acodec', 'libmp3lame',
            '-y',
            audio_output_path
        ]
        
        subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        print(f"✓ Áudio extraído para: {audio_output_path}\n")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("⚠ ffmpeg não encontrado ou erro ao extrair áudio")
        print("  Instale com: sudo apt install ffmpeg  (Linux)")
        print("  ou: brew install ffmpeg  (Mac)")
        print("  Continuando sem áudio...\n")
        return False


def play_audio_thread(audio_path):
    try:
        subprocess.run(
            ['ffplay', '-nodisp', '-autoexit', audio_path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except FileNotFoundError:
        pass


def convert_to_bw_first(video_path, bw_output_path):
    print(f"PASSO 1: Convertendo '{video_path}' para preto e branco...")
    
    cap = cv2.VideoCapture(video_path)
    
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = float(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(bw_output_path, fourcc, fps, (width, height), False)
    
    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        out.write(gray)
        
        frame_count += 1
        if frame_count % 30 == 0:
            print(f"  Processando: {frame_count}/{total_frames} frames ({(frame_count/total_frames*100):.1f}%)")
    
    cap.release()
    out.release()
    
    print(f"✓ Vídeo P&B salvo em: {bw_output_path}\n")


def video_to_ascii_from_bw(bw_video_path, output_width=None, output_height=None, target_fps=24, audio_path=None):
    term_width, term_height = get_terminal_size()
    
    available_height = term_height - 3
    
    if output_width is None:
        output_width = term_width - 2
    
    if output_height is None:
        output_height = available_height
    
    print("PASSO 2: Convertendo vídeo P&B para ASCII art...")
    print(f"Terminal: {term_width}x{term_height}")
    print(f"ASCII: {output_width}x{output_height} caracteres")
    print(f"FPS: {target_fps}")
    print("Pressione Ctrl+C para parar\n")
    
    audio_thread = None
    if audio_path and os.path.exists(audio_path):
        print("🔊 Iniciando áudio...\n")
        audio_thread = threading.Thread(
            target=play_audio_thread,
            args=(audio_path,),
            daemon=True
        )
        audio_thread.start()
        time.sleep(0.5)
    
    cap = cv2.VideoCapture(bw_video_path)
    
    frame_delay = 1.0 / target_fps
    
    try:
        while True:
            start_time = time.time()
            
            ret, frame = cap.read()
            if not ret:
                break
            
            if len(frame.shape) == 3:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            else:
                gray = frame
            
            resized = cv2.resize(gray, (output_width, output_height))
            
            ascii_frame = ""
            for row in resized:
                for pixel in row:
                    char_index = int((pixel / 255) * (len(ASCII_CHARS) - 1))
                    ascii_frame += ASCII_CHARS[char_index]
                ascii_frame += "\n"
            
            print("\033[H\033[J", end="")
            print(ascii_frame, end="")
            
            elapsed_time = time.time() - start_time
            sleep_time = frame_delay - elapsed_time
            
            if sleep_time > 0:
                time.sleep(sleep_time)
    
    except KeyboardInterrupt:
        print("\n\n⏹ Reprodução interrompida")
    
    finally:
        cap.release()


def main(video_path, width=None, height=None, fps=24, with_audio=True):
    video_name = os.path.splitext(video_path)[0]
    bw_output = f"{video_name}_bw.mp4"
    audio_output = f"{video_name}_audio.mp3"
    
    audio_path = None
    if with_audio:
        if extract_audio(video_path, audio_output):
            audio_path = audio_output
    
    convert_to_bw_first(video_path, bw_output)
    
    video_to_ascii_from_bw(bw_output, width, height, fps, audio_path)


if __name__ == "__main__":
    main("waifus.mp4", fps=24, with_audio=True)
