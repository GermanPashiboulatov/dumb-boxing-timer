# Собирает app/sounds/bells.js (колокол CC0 для user1) из boxing-bell-signals.wav, источник в README.md рядом. Нужен ffmpeg
# (или путь к нему в переменной FFMPEG). Запуск: python make_bells.py
import base64, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'boxing-bell-signals.wav')
OUT = os.path.join(HERE, 'bells.js')
LEN = 3  # с: первый удар
NAMES = {'user1': {'ru': 'Боксёрский гонг', 'en': 'Boxing bell', 'es': 'Campana de boxeo', 'zh': '拳击铃'}}
CREDIT = 'Boxing bell: Mateusz_Chenc (Freesound, CC0)'

mp3 = subprocess.run([os.environ.get('FFMPEG', 'ffmpeg'), '-v', 'error', '-i', SRC, '-af', f'atrim=0:{LEN},afade=t=out:st={LEN - 0.5}:d=0.5',
                      '-ac', '1', '-b:a', '96k', '-f', 'mp3', '-'], capture_output=True, check=True).stdout
open(OUT, 'w', encoding='utf-8', newline='\n').write(
    '// колокол CC0 с Freesound, собран make_bells.py, источник в app/sounds/README.md\n'
    f'window.USER_SND={{user1:"{base64.b64encode(mp3).decode()}",\n'
    f'names:{json.dumps(NAMES, ensure_ascii=False)},\ncredit:{json.dumps(CREDIT)}}};\n')
print('OK', OUT, os.path.getsize(OUT) // 1024, 'KB')
