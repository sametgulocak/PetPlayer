@echo off
cd /d "%~dp0"
if not exist libmpv-2.dll ( echo libmpv-2.dll bulunamadi & goto fail )
if not exist icon.png ( echo icon.png bulunamadi & goto fail )

rem Paketleme icin ayri ve kucuk bir sanal ortam
if not exist .venv-build python -m venv .venv-build || goto fail
.venv-build\Scripts\python -m pip install PySide6-Essentials mpv pyinstaller || goto fail

rem EXE ikonu icin icon.png'den icon.ico uret
.venv-build\Scripts\python -c "import sys; from PySide6.QtGui import QImage; from PySide6.QtCore import Qt; i=QImage('icon.png').scaled(256,256,Qt.KeepAspectRatio,Qt.SmoothTransformation); sys.exit(0 if i.save('icon.ico') else 1)" || goto fail

.venv-build\Scripts\pyinstaller --noconfirm --clean --windowed --name PetPlayer --icon icon.ico --add-binary "libmpv-2.dll;." --add-data "icon.png;." main.py || goto fail

echo.
echo TAMAM: dist\PetPlayer\PetPlayer.exe
pause
exit /b 0

:fail
echo.
echo HATA: yukaridaki ciktiyi gonder
pause
exit /b 1
